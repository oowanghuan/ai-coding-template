"""Manual checkpoint file work must not block an unrelated live Worker."""
import json
import threading
import time
import unittest
from unittest.mock import patch

import test_preservation_concurrency as helpers
import test_lifecycle as fixtures
from framework.local import handoff
from framework.local.storage import authority_lock, atomic_json
from framework.recovery.checkpoint import load_snapshot


class ManualCheckpointConcurrencyTests(unittest.TestCase):
    # Reuse fixture setup only, without inheriting or recounting its test cases.
    for _name in ('setUp', 'initial', 'state', 'change', 'result', 'enable', 'event',
                  'claim', 'stop_owned', 'bound', 'start', 'finish',
                  'running_independent'):
        locals()[_name] = getattr(helpers.PreservationConcurrencyTests, _name)
    del _name

    def capture(self, job):
        return handoff.checkpoint(self.root, job['authority'], 'principal-a', remaining=['continue'])

    def test_slow_manual_checkpoint_keeps_independent_worker_running(self):
        job = self.bound()
        other, active = self.running_independent()
        original = handoff.create_snapshot
        def slow(*args, **kwargs):
            time.sleep(3.2)  # Exceeds the unchanged runtime guard's 2-second bound.
            return original(*args, **kwargs)
        try:
            with patch.object(handoff, 'create_snapshot', side_effect=slow):
                receipt = self.capture(job)
            observed = other['registry'].status('synthetic', active['invocation_id'])
            print(json.dumps({'manual_checkpoint_concurrency': {
                'delay_seconds': 3.2, 'independent_state': observed['state'],
                'stop_reason': observed.get('stop_reason'),
                'checkpoint_saved': bool(receipt['checkpoint_id']), 'provider_calls': 0}}), flush=True)
            self.assertEqual(observed['state'], 'running')
        finally:
            other['registry'].stop('synthetic', active['invocation_id'])
            self.finish(other, active)

    def test_other_worker_heartbeat_and_operation_survive_capture(self):
        job = self.bound(); other = self.bound('c'); original = handoff.create_snapshot
        updates = []
        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            self.event('c', 'heartbeat'); updates.append(self.state())
            return result
        with patch.object(handoff, 'create_snapshot', side_effect=capture):
            receipt = self.capture(job)
        latest = self.state()
        for key, value in updates[0]['operations'].items():
            self.assertEqual(latest['operations'][key], value)
        self.assertEqual(latest['worker_runtime']['workers']['worker-c'],
                         updates[0]['worker_runtime']['workers']['worker-c'])
        self.assertEqual(latest['workspaces'][other['authority']['workspace_id']],
                         updates[0]['workspaces'][other['authority']['workspace_id']])
        self.assertEqual(latest['snapshot']['assignments'][0]['last_checkpoint'], receipt['checkpoint_id'])

    def test_same_worker_disable_rejects_stale_commit_and_retains_artifact(self):
        job = self.bound(); original = handoff.create_snapshot; updates = []
        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            self.event('a', 'disable'); updates.append(self.store.path.read_bytes())
            return result
        with patch.object(handoff, 'create_snapshot', side_effect=capture):
            with self.assertRaisesRegex(ValueError, 'state changed'):
                self.capture(job)
        self.assertEqual(self.store.path.read_bytes(), updates[0])
        self.assertEqual(len(list((self.root/'.ai-org/checkpoints').iterdir())), 1)
        self.assertFalse(self.state()['snapshot']['assignments'][0]['last_checkpoint'])

    def test_concurrent_captures_commit_one_pin_and_retain_both_artifacts(self):
        job = self.bound(); original = handoff.create_snapshot
        barrier = threading.Barrier(2); results = []; errors = []
        def capture(*args, **kwargs):
            barrier.wait(8); return original(*args, **kwargs)
        def run():
            try: results.append(self.capture(job))
            except Exception as error: errors.append(error)
        with patch.object(handoff, 'create_snapshot', side_effect=capture):
            threads = [threading.Thread(target=run) for _ in range(2)]
            for thread in threads: thread.start()
            for thread in threads: thread.join(15)
        self.assertTrue(all(not t.is_alive() for t in threads))
        self.assertEqual(len(results), 1); self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], ValueError); self.assertIn('state changed', str(errors[0]))
        self.assertEqual(len(list((self.root/'.ai-org/checkpoints').iterdir())), 2)
        self.assertEqual(len([o for o in self.state()['operations'].values() if o['action']=='checkpoint']), 1)

    def test_real_revocation_still_stops_other_worker_during_file_work(self):
        job = self.bound(); other, active = self.running_independent()
        original = handoff.create_snapshot; entered = threading.Event(); release = threading.Event()
        results = []; errors = []
        def capture(*args, **kwargs):
            entered.set()
            if not release.wait(10): raise TimeoutError('fixture release not received')
            return original(*args, **kwargs)
        def run():
            try: results.append(self.capture(job))
            except Exception as error: errors.append(error)
        with patch.object(handoff, 'create_snapshot', side_effect=capture):
            thread = threading.Thread(target=run); thread.start()
            try:
                self.assertTrue(entered.wait(5)); started = time.monotonic()
                self.event('c', 'quota_limited'); done = self.finish(other, active)
                elapsed = time.monotonic()-started
                self.assertEqual(done['stop_reason'], 'authority_revoked'); self.assertLess(elapsed, 5)
                self.assertFalse(release.is_set())
                print(json.dumps({'manual_checkpoint_revocation': {
                    'elapsed_seconds': elapsed, 'stop_reason': done['stop_reason'],
                    'file_work_still_blocked': True, 'writer_stop_confirmed': done['writer_stop_confirmed']}}), flush=True)
            finally: release.set(); thread.join(15)
        self.assertFalse(thread.is_alive()); self.assertEqual(errors, []); self.assertEqual(len(results), 1)
        self.assertTrue(self.state()['worker_runtime']['groups']['Q2']['limited'])

    def test_checkpoint_is_not_late_byte_or_stopped_writer_proof(self):
        job = self.bound(); receipt = self.capture(job)
        manifest = load_snapshot(self.root/receipt['path'], receipt['manifest_sha256'])
        (job['cwd']/'src/base.txt').write_text('late dirty bytes')
        state = self.state(); workspace = state['workspaces'][job['authority']['workspace_id']]
        with self.assertRaisesRegex(ValueError, 'workspace differs'):
            handoff.check_workspace_snapshot(self.root, workspace, manifest)
        self.assertEqual(workspace['state'], 'prepared')
        self.assertEqual((job['cwd']/'src/base.txt').read_text(), 'late dirty bytes')

    def test_contract_change_during_capture_cannot_publish_old_pin(self):
        job = self.bound(); original = handoff.create_snapshot; updated = []
        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            with authority_lock(self.root):
                state = self.store._read()
                state['snapshot']['work_packages'][0]['forbidden_paths'].append('src/a/restricted')
                atomic_json(self.store.path, state); updated.append(self.store.path.read_bytes())
            return result
        with patch.object(handoff, 'create_snapshot', side_effect=capture):
            with self.assertRaisesRegex(ValueError, 'state changed'): self.capture(job)
        self.assertEqual(self.store.path.read_bytes(), updated[0])
        self.assertEqual(len(list((self.root/'.ai-org/checkpoints').iterdir())), 1)

    def test_real_start_during_capture_keeps_launch_intent_and_rejects_stale_pin(self):
        job = self.bound(); original = handoff.create_snapshot; starts = []
        def capture(*args, **kwargs):
            result = original(*args, **kwargs); starts.append(self.start(job)); return result
        try:
            with patch.object(handoff, 'create_snapshot', side_effect=capture):
                with self.assertRaisesRegex(ValueError, 'state changed'): self.capture(job)
            state = self.state(); workspace = state['workspaces'][job['authority']['workspace_id']]
            self.assertEqual(workspace['run']['invocation_id'], starts[0]['invocation_id'])
            self.assertNotIn('checkpoint', workspace)
            self.assertEqual(len([o for o in state['operations'].values() if o['action']=='provider-run-begin']), 1)
        finally:
            if starts: self.finish(job, starts[0])

    def test_commit_rechecks_time_after_file_work(self):
        job = self.bound(); before = self.store.path.read_bytes()
        # Capture timestamp is valid; the lease expires before commit validation.
        with patch.object(handoff, 'now', side_effect=[fixtures.AT, fixtures.later(1000), fixtures.later(1000)]):
            with self.assertRaises(ValueError): self.capture(job)
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual(len(list((self.root/'.ai-org/checkpoints').iterdir())), 1)
