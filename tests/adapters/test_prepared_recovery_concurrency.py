"""Prepared recovery lock/race integration in isolated fixed-process fixtures."""
import time
import threading
import unittest
from unittest.mock import patch

import test_preservation_concurrency as fixtures
import test_lifecycle as clock
from framework.local import handoff
from framework.local.runner import prepare
from framework.local.storage import atomic_json


class PreparedRecoveryConcurrencyTests(unittest.TestCase):
    for _name in ('setUp', 'initial', 'state', 'change', 'result', 'enable', 'event',
                  'claim', 'stop_owned', 'bound', 'start', 'finish', 'running_independent'):
        locals()[_name] = getattr(fixtures.PreservationConcurrencyTests, _name)
    del _name

    def prepared(self):
        credentials = self.result('claim', dict(wp_id='WP-A', worker_id='worker-a',
            session_id='session-a', lease_seconds=600, execution_domain='direct-local-only'), actor='principal-a')
        prepare(self.root, credentials, 'principal-a', self.state()['revision'], 'prepare-old')
        handoff.checkpoint(self.root, credentials, 'principal-a', remaining=['continue local work'])
        return credentials

    def recover(self, credentials, revision=None):
        return handoff.recover_prepared(self.root, credentials, 'principal-a',
            self.state()['revision'] if revision is None else revision, 'recover-prepared')

    def test_slow_prepared_recovery_keeps_independent_worker_running(self):
        credentials = self.prepared(); other, active = self.running_independent()
        original = handoff.checked_checkpoint
        def slow(*args, **kwargs): time.sleep(3.2); return original(*args, **kwargs)
        try:
            with patch.object(handoff, 'checked_checkpoint', side_effect=slow): self.recover(credentials)
            self.assertEqual(other['registry'].status('synthetic', active['invocation_id'])['state'], 'running')
        finally:
            other['registry'].stop('synthetic', active['invocation_id']); self.finish(other, active)

    def blocked_recovery(self, credentials, while_blocked):
        entered = threading.Event(); release = threading.Event(); errors = []; results = []
        original = handoff.checked_checkpoint; revision = self.state()['revision']
        def blocked(*args, **kwargs):
            entered.set()
            if not release.wait(12): raise TimeoutError('fixture release timeout')
            return original(*args, **kwargs)
        def recover():
            try: results.append(self.recover(credentials, revision))
            except Exception as error: errors.append(error)
        with patch.object(handoff, 'checked_checkpoint', side_effect=blocked):
            thread = threading.Thread(target=recover); thread.start()
            try:
                self.assertTrue(entered.wait(8)); while_blocked()
                self.assertFalse(release.is_set())
            finally: release.set(); thread.join(15)
        self.assertFalse(thread.is_alive()); self.assertEqual(results, [])
        self.assertEqual(len(errors), 1); self.assertRegex(str(errors[0]), 'revision conflict')

    def test_run_begin_wins_while_recovery_verifies_files(self):
        credentials = self.prepared()
        def launch_intent():
            self.result('run-begin', dict(credentials, path='src/a/result.txt', content_sha256='a' * 64), actor='principal-a')
        self.blocked_recovery(credentials, launch_intent)
        workspace = self.state()['workspaces'][credentials['workspace_id']]
        self.assertEqual(workspace['state'], 'launching')
        self.assertIsNotNone(workspace['run'])
        self.assertFalse(any(x['action'] == 'recover-prepared' for x in self.state()['operations'].values()))

    def test_real_revocation_is_timely_while_recovery_files_are_blocked(self):
        credentials = self.prepared(); other, active = self.running_independent()
        def revoke():
            started = time.monotonic(); self.event('c', 'quota_limited')
            done = self.finish(other, active)
            self.assertEqual(done['stop_reason'], 'authority_revoked')
            self.assertLess(time.monotonic() - started, 5)
        self.blocked_recovery(credentials, revoke)
        self.assertTrue(self.state()['worker_runtime']['groups']['Q2']['limited'])
        self.assertEqual(self.state()['workspaces'][credentials['workspace_id']]['state'], 'prepared')

    def test_concurrent_original_operation_commits_once_then_replays(self):
        credentials = self.prepared(); revision = self.state()['revision']
        barrier = threading.Barrier(2); results = []; errors = []; original = handoff.checked_checkpoint
        def verify(*args, **kwargs):
            result = original(*args, **kwargs); barrier.wait(10); return result
        def recover():
            try: results.append(self.recover(credentials, revision))
            except Exception as error: errors.append(error)
        with patch.object(handoff, 'checked_checkpoint', side_effect=verify):
            threads = [threading.Thread(target=recover) for _ in range(2)]
            for thread in threads: thread.start()
            for thread in threads: thread.join(15)
        self.assertFalse(any(thread.is_alive() for thread in threads)); self.assertEqual(errors, [])
        self.assertEqual(sorted(r['replayed'] for r in results), [False, True])
        self.assertEqual(results[0]['operation'], results[1]['operation'])
        self.assertEqual(self.state()['revision'], revision + 1)

    def test_quota_limited_old_worker_can_recover_without_becoming_claimable(self):
        credentials = self.prepared(); self.event('a', 'quota_limited')
        receipt = self.recover(credentials)['operation']['result']
        self.assertEqual(receipt['execution_observed'], 'never_launched')
        self.assertTrue(self.state()['worker_runtime']['groups']['Q1']['limited'])
        with self.assertRaises(ValueError): self.store.guard(credentials, 'principal-a')

    def test_authorization_expiry_during_file_work_rejects_commit(self):
        state = self.state(); state['snapshot']['authorizations'][0]['expires_at'] = clock.later(2)
        atomic_json(self.store.path, state); credentials = self.prepared()
        before = self.store.path.read_bytes()
        with patch('framework.local.store.now', side_effect=[clock.AT, clock.later(3)]):
            with self.assertRaisesRegex(ValueError, 'authorization.*expired'): self.recover(credentials)
        self.assertEqual(before, self.store.path.read_bytes())

    def test_unversioned_state_change_cannot_be_overwritten(self):
        credentials = self.prepared()
        def mutate():
            state = self.state(); state['workspaces'][credentials['workspace_id']]['handoff_required'] = True
            atomic_json(self.store.path, state)
        self.blocked_recovery(credentials, mutate)
        workspace = self.state()['workspaces'][credentials['workspace_id']]
        self.assertEqual(workspace['state'], 'prepared'); self.assertTrue(workspace['handoff_required'])
