"""Author-run handoff contention: real Store, Git and fixed processes, no providers."""
import json
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import patch

import test_preservation_concurrency as helpers
import test_lifecycle as fixtures
from framework.local import handoff
from framework.local.storage import authority_lock, atomic_json, workspace_work_lock


class HandoffFileWorkTests(unittest.TestCase):
    for _name in ('setUp', 'initial', 'state', 'change', 'result', 'enable', 'event',
                  'claim', 'stop_owned', 'bound', 'start', 'finish', 'running_independent'):
        locals()[_name] = getattr(helpers.PreservationConcurrencyTests, _name)
    del _name

    def stopped_job(self):
        job = self.bound()
        self.result('run-begin', dict(job['authority'], path='src/a/result.txt', content_sha256='a' * 64),
                    actor='principal-a')
        process = subprocess.Popen([sys.executable, '-I', '-B', '-S', '-c',
                                    "from pathlib import Path;Path('src/a').mkdir(exist_ok=True);"
                                    "Path('src/a/result.txt').write_text('preserved result')"],
                                   cwd=job['cwd'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, start_new_session=True)
        self.addCleanup(lambda: process.poll() is None and process.kill())
        self.store.workspace_phase(job['authority'], 'principal-a', 'launching', 'running',
                                   run=dict(state='running', pid=process.pid, process_group=process.pid,
                                            unknown_operations=[]))
        self.assertEqual(process.wait(timeout=5), 0)
        self.result('revoke', dict(assignment_id=job['authority']['assignment_id'], reason='handoff fixture'))
        handoff.checkpoint(self.root, job['authority'], 'principal-a')
        handoff.confirm_stopped(self.root, job['authority'], 'principal-a', process)
        return job

    def restore(self, new, op='prepare-takeover'):
        return handoff.prepare_handoff(self.root, new, 'principal-b', self.state()['revision'], op)

    def slow_path(self, mode):
        self.stopped_job()
        new = self.claim('b', wp='WP-A') if mode == 'restore' else None
        other, active = self.running_independent()
        name = 'restore_snapshot' if mode == 'restore' else 'checked_checkpoint'
        original = getattr(handoff, name)
        def slow(*args, **kwargs):
            time.sleep(3.2)
            return original(*args, **kwargs)
        try:
            with patch.object(handoff, name, side_effect=slow):
                if mode == 'restore':
                    self.restore(new)
                elif mode == 'claim':
                    self.claim('b', wp='WP-A')
                else:
                    self.result('dispatch-next', {'lease_seconds': 600})
            observed = other['registry'].status('synthetic', active['invocation_id'])
            print(json.dumps({'handoff_file_work': dict(path=mode, delay_seconds=3.2,
                independent_state=observed['state'], stop_reason=observed.get('stop_reason'),
                provider_calls=0)}), flush=True)
            self.assertEqual(observed['state'], 'running')
        finally:
            other['registry'].stop('synthetic', active['invocation_id']); self.finish(other, active)

    def test_slow_claim_keeps_independent_worker_running(self):
        self.slow_path('claim')

    def test_slow_dispatch_keeps_independent_worker_running(self):
        self.slow_path('dispatch')

    def test_slow_restore_keeps_independent_worker_running(self):
        self.slow_path('restore')

    def revoke_during_file_work(self, mode):
        self.stopped_job()
        new = self.claim('b', wp='WP-A') if mode == 'restore' else None
        other, active = self.running_independent()
        entered = threading.Event(); release = threading.Event(); results = []; errors = []
        name = 'restore_snapshot' if mode == 'restore' else 'checked_checkpoint'
        original = getattr(handoff, name)
        def blocked(*args, **kwargs):
            entered.set()
            if not release.wait(12): raise TimeoutError('fixture release timeout')
            return original(*args, **kwargs)
        def run():
            try: results.append(self.restore(new) if mode == 'restore' else self.claim('b', wp='WP-A'))
            except Exception as error: errors.append(error)
        with patch.object(handoff, name, side_effect=blocked):
            thread = threading.Thread(target=run); thread.start()
            try:
                self.assertTrue(entered.wait(8)); started = time.monotonic()
                self.event('c', 'quota_limited'); done = self.finish(other, active)
                elapsed = time.monotonic() - started
                self.assertEqual(done['stop_reason'], 'authority_revoked'); self.assertLess(elapsed, 5)
                self.assertFalse(release.is_set())
                print(json.dumps({'handoff_revocation': dict(path=mode, elapsed_seconds=elapsed,
                    stop_reason=done['stop_reason'], file_work_still_blocked=True)}), flush=True)
            finally:
                release.set(); thread.join(15)
                other['registry'].stop('synthetic', active['invocation_id']); self.finish(other, active)
        self.assertFalse(thread.is_alive())
        if mode == 'claim':
            # The public claim API still requires the exact expected revision.
            self.assertEqual(results, []); self.assertEqual(len(errors), 1)
            self.assertIn('revision conflict', str(errors[0]))
        else:
            self.assertEqual(errors, []); self.assertEqual(len(results), 1)
        self.assertTrue(self.state()['worker_runtime']['groups']['Q2']['limited'])

    def test_real_revocation_during_claim_validation_is_timely(self):
        self.revoke_during_file_work('claim')

    def test_real_revocation_during_restore_is_timely(self):
        self.revoke_during_file_work('restore')

    def test_unrelated_commit_during_claim_conflicts_without_overwriting_it(self):
        self.stopped_job(); original = handoff.checked_checkpoint; saved = []
        def checking(*args, **kwargs):
            value = original(*args, **kwargs)
            self.event('c', 'heartbeat'); saved.append(self.store.path.read_bytes()); return value
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            with self.assertRaisesRegex(ValueError, 'revision conflict'): self.claim('b', wp='WP-A')
        self.assertEqual(self.store.path.read_bytes(), saved[0])
        self.assertEqual(len(self.state()['snapshot']['assignments']), 1)

    def test_same_revision_mutation_cannot_bypass_claim_snapshot_check(self):
        job = self.stopped_job(); original = handoff.checked_checkpoint; saved = []
        def checking(*args, **kwargs):
            value = original(*args, **kwargs)
            with authority_lock(self.root):
                state = self.store._read()
                state['workspaces'][job['authority']['workspace_id']]['run']['unknown_operations'].append(
                    {'id': 'fixture-unknown', 'kind': 'provider', 'state': 'unknown'})
                atomic_json(self.store.path, state); saved.append(self.store.path.read_bytes())
            return value
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            with self.assertRaisesRegex(ValueError, 'revision conflict'): self.claim('b', wp='WP-A')
        self.assertEqual(self.store.path.read_bytes(), saved[0])

    def competing_claims(self, same_operation):
        self.stopped_job(); original = handoff.checked_checkpoint; barrier = threading.Barrier(2)
        revision = self.state()['revision']; results = []; errors = []
        payload = dict(wp_id='WP-A', worker_id='worker-b', session_id='session-b', lease_seconds=600)
        def checking(*args, **kwargs):
            value = original(*args, **kwargs); barrier.wait(8); return value
        def run(index):
            try:
                results.append(self.store.change('claim', payload, 'principal-b', revision,
                    'competing' if same_operation else 'competing-' + str(index), at=fixtures.AT))
            except Exception as error: errors.append(error)
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            threads = [threading.Thread(target=run, args=(index,)) for index in range(2)]
            for thread in threads: thread.start()
            for thread in threads: thread.join(15)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(self.state()['snapshot']['assignments']), 2)
        if same_operation:
            self.assertEqual(errors, []); self.assertEqual(len(results), 2)
            self.assertEqual(sorted(r['replayed'] for r in results), [False, True])
            self.assertEqual(results[0]['operation'], results[1]['operation'])
        else:
            self.assertEqual(len(results), 1); self.assertEqual(len(errors), 1)
            self.assertIn('revision conflict', str(errors[0]))

    def test_concurrent_same_claim_replays_one_committed_receipt(self):
        self.competing_claims(True)

    def test_concurrent_distinct_claims_cannot_both_commit(self):
        self.competing_claims(False)

    def test_claim_rechecks_elapsed_worker_heartbeat_after_file_work(self):
        self.stopped_job(); original = handoff.checked_checkpoint; clock = [fixtures.AT]
        before = self.store.path.read_bytes()
        def checking(*args, **kwargs):
            value = original(*args, **kwargs); clock[0] = fixtures.later(121); return value
        payload = dict(wp_id='WP-A', worker_id='worker-b', session_id='session-b', lease_seconds=600)
        with patch('framework.local.store.now', side_effect=lambda: clock[0]), \
                patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            with self.assertRaisesRegex(ValueError, 'heartbeat expired'):
                self.store.change('claim', payload, 'principal-b', self.state()['revision'], 'late-claim')
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_restore_preserves_unrelated_heartbeat_and_operations(self):
        self.stopped_job(); new = self.claim('b', wp='WP-A'); original = handoff.restore_snapshot; saved = []
        def restoring(*args, **kwargs):
            value = original(*args, **kwargs); self.event('c', 'heartbeat'); saved.append(self.state()); return value
        with patch.object(handoff, 'restore_snapshot', side_effect=restoring): self.restore(new)
        latest = self.state()
        self.assertEqual(latest['worker_runtime']['workers']['worker-c'], saved[0]['worker_runtime']['workers']['worker-c'])
        for key, value in saved[0]['operations'].items(): self.assertEqual(latest['operations'][key], value)
        self.assertEqual(latest['workspaces'][new['workspace_id']]['state'], 'prepared')

    def test_target_revoked_during_restore_keeps_unknown_and_artifact(self):
        self.stopped_job(); new = self.claim('b', wp='WP-A'); original = handoff.restore_snapshot
        def restoring(*args, **kwargs):
            value = original(*args, **kwargs); self.event('b', 'disable'); return value
        with patch.object(handoff, 'restore_snapshot', side_effect=restoring):
            with self.assertRaisesRegex(ValueError, 'fenced'): self.restore(new)
        target = self.state()['workspaces'][new['workspace_id']]
        self.assertEqual(target['state'], 'unknown'); self.assertNotIn('restored', target)
        self.assertEqual((self.root/target['path']/'src/a/result.txt').read_text(), 'preserved result')
        with self.assertRaises(ValueError): self.store.guard(new, 'principal-b')

    def test_source_metadata_changed_during_restore_cannot_be_accepted(self):
        job = self.stopped_job(); new = self.claim('b', wp='WP-A'); original = handoff.restore_snapshot
        def restoring(*args, **kwargs):
            value = original(*args, **kwargs)
            with authority_lock(self.root):
                state = self.store._read()
                state['workspaces'][job['authority']['workspace_id']]['run']['unknown_operations'].append(
                    {'id': 'fixture-unknown', 'kind': 'provider', 'state': 'unknown'})
                atomic_json(self.store.path, state)
            return value
        with patch.object(handoff, 'restore_snapshot', side_effect=restoring):
            with self.assertRaisesRegex(ValueError, 'restore state changed'): self.restore(new)
        target = self.state()['workspaces'][new['workspace_id']]
        self.assertEqual(target['state'], 'creating'); self.assertNotIn('restored', target)

    def test_concurrent_same_target_restore_is_rejected_before_writes(self):
        self.stopped_job(); new = self.claim('b', wp='WP-A'); original = handoff.restore_snapshot
        def restoring(*args, **kwargs):
            before = self.store.path.read_bytes()
            for op in ('prepare-takeover', 'different-operation'):
                with self.assertRaisesRegex(ValueError, 'file work already in progress'): self.restore(new, op)
                self.assertEqual(self.store.path.read_bytes(), before)
            # A separate process also sees the same busy inode; this isn't just
            # thread-local exclusion. The child inherits the outer test sandbox.
            path = next((self.root/'.ai-org/workspace-locks').iterdir())
            code = "import fcntl,sys;f=open(sys.argv[1],'r+');\ntry:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)\nexcept BlockingIOError:sys.exit(42)"
            child = subprocess.run([sys.executable, '-I', '-B', '-S', '-c', code, str(path)], timeout=5)
            self.assertEqual(child.returncode, 42)
            return original(*args, **kwargs)
        with patch.object(handoff, 'restore_snapshot', side_effect=restoring): first = self.restore(new)
        before = self.store.path.read_bytes(); replay = self.restore(new)
        self.assertTrue(replay['replayed']); self.assertEqual(first['operation'], replay['operation'])
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_restore_failure_preserves_partial_target_and_refuses_automatic_retry(self):
        self.stopped_job(); new = self.claim('b', wp='WP-A'); original = handoff.checked_checkpoint; calls = []
        def checking(*args, **kwargs):
            calls.append(1)
            if len(calls) == 2: raise OSError('injected final validation failure')
            return original(*args, **kwargs)
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            with self.assertRaisesRegex(OSError, 'final validation'): self.restore(new)
        target = self.state()['workspaces'][new['workspace_id']]
        artifact = self.root/target['path']/'src/a/result.txt'
        self.assertEqual(target['state'], 'creating'); self.assertNotIn('restored', target)
        self.assertEqual(artifact.read_text(), 'preserved result'); before = self.store.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'requires reconciliation'): self.restore(new)
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual(artifact.read_text(), 'preserved result')
        # The failed operation releases its OS lock, without declaring recovery complete.
        with workspace_work_lock(self.root, new['workspace_id']): pass

    def test_restore_rechecks_elapsed_lease_before_prepared_commit(self):
        self.stopped_job(); new = self.claim('b', wp='WP-A'); original = handoff.restore_snapshot
        clock = [fixtures.AT]
        def restoring(*args, **kwargs):
            value = original(*args, **kwargs); clock[0] = fixtures.later(1000); return value
        with patch.object(handoff, 'now', side_effect=lambda: clock[0]), \
                patch.object(handoff, 'restore_snapshot', side_effect=restoring):
            with self.assertRaisesRegex(ValueError, 'expired'): self.restore(new)
        target = self.state()['workspaces'][new['workspace_id']]
        self.assertEqual(target['state'], 'creating'); self.assertNotIn('restored', target)
