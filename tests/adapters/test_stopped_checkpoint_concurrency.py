"""Stopped-writer validation alongside a real, unrelated supervised Worker."""
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import patch

import test_preservation_concurrency as helpers
from framework.local import handoff
from framework.local.storage import authority_lock, atomic_json


class StoppedCheckpointConcurrencyTests(unittest.TestCase):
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
        self.event('a', 'quota_limited')
        handoff.checkpoint(self.root, job['authority'], 'principal-a')
        return job, process

    def confirm(self, job, process):
        return handoff.confirm_stopped(self.root, job['authority'], 'principal-a', process)

    def test_slow_stopped_validation_keeps_independent_worker_running(self):
        job, process = self.stopped_job(); other, active = self.running_independent()
        original = handoff.checked_checkpoint
        def slow(*args, **kwargs):
            time.sleep(3.2)
            return original(*args, **kwargs)
        try:
            with patch.object(handoff, 'checked_checkpoint', side_effect=slow):
                result = self.confirm(job, process)
            observed = other['registry'].status('synthetic', active['invocation_id'])
            print(json.dumps({'stopped_checkpoint_concurrency': dict(delay_seconds=3.2,
                independent_state=observed['state'], stop_reason=observed.get('stop_reason'),
                confirmed_exit_code=result['exit_code'], provider_calls=0)}), flush=True)
            self.assertEqual(observed['state'], 'running')
        finally:
            other['registry'].stop('synthetic', active['invocation_id']); self.finish(other, active)

    def test_unrelated_heartbeat_and_operations_survive_stop_commit(self):
        job, process = self.stopped_job(); original = handoff.checked_checkpoint; observed = []
        def checking(*args, **kwargs):
            result = original(*args, **kwargs)
            self.event('c', 'heartbeat'); observed.append(self.state())
            return result
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking): self.confirm(job, process)
        state = self.state()
        self.assertEqual(state['worker_runtime']['workers']['worker-c'], observed[0]['worker_runtime']['workers']['worker-c'])
        for key, value in observed[0]['operations'].items(): self.assertEqual(state['operations'][key], value)
        self.assertEqual(state['workspaces'][job['authority']['workspace_id']]['state'], 'stopped')

    def test_same_worker_disable_during_validation_rejects_stale_commit(self):
        job, process = self.stopped_job(); original = handoff.checked_checkpoint; observed = []
        def checking(*args, **kwargs):
            result = original(*args, **kwargs)
            self.event('a', 'disable'); observed.append(self.store.path.read_bytes())
            return result
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            with self.assertRaisesRegex(ValueError, 'state changed'): self.confirm(job, process)
        self.assertEqual(self.store.path.read_bytes(), observed[0])
        self.assertEqual(self.state()['workspaces'][job['authority']['workspace_id']]['state'], 'unknown')

    def test_new_checkpoint_during_validation_rejects_old_confirmation(self):
        job, process = self.stopped_job(); original = handoff.checked_checkpoint; observed = []
        def checking(*args, **kwargs):
            result = original(*args, **kwargs)
            handoff.checkpoint(self.root, job['authority'], 'principal-a')
            observed.append(self.store.path.read_bytes()); return result
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            with self.assertRaisesRegex(ValueError, 'state changed'): self.confirm(job, process)
        self.assertEqual(self.store.path.read_bytes(), observed[0])
        self.assertEqual(len(self.state()['snapshot']['checkpoints']), 2)

    def test_new_unknown_operation_during_validation_preserves_unknown(self):
        job, process = self.stopped_job(); original = handoff.checked_checkpoint; observed = []
        def checking(*args, **kwargs):
            result = original(*args, **kwargs)
            with authority_lock(self.root):
                state = self.store._read()
                state['workspaces'][job['authority']['workspace_id']]['run']['unknown_operations'].append(
                    {'id': 'fixture-unknown', 'kind': 'provider', 'state': 'unknown'})
                atomic_json(self.store.path, state); observed.append(self.store.path.read_bytes())
            return result
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            with self.assertRaisesRegex(ValueError, 'state changed'): self.confirm(job, process)
        self.assertEqual(self.store.path.read_bytes(), observed[0])

    def test_concurrent_stop_confirmations_commit_only_once(self):
        job, process = self.stopped_job(); original = handoff.checked_checkpoint
        barrier = threading.Barrier(2); results = []; errors = []
        def checking(*args, **kwargs):
            barrier.wait(8); return original(*args, **kwargs)
        def run():
            try: results.append(self.confirm(job, process))
            except Exception as error: errors.append(error)
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            threads = [threading.Thread(target=run) for _ in range(2)]
            for thread in threads: thread.start()
            for thread in threads: thread.join(15)
        self.assertTrue(all(not t.is_alive() for t in threads))
        self.assertEqual(len(results), 1); self.assertEqual(len(errors), 1)
        self.assertIn('state changed', str(errors[0]))
        self.assertEqual(len([r for r in self.state()['operations'].values() if r['action'] == 'confirmed-stop']), 1)

    def test_actual_revocation_still_stops_independent_worker_while_validation_waits(self):
        job, process = self.stopped_job(); other, active = self.running_independent()
        entered = threading.Event(); release = threading.Event(); original = handoff.checked_checkpoint
        results = []; errors = []
        def checking(*args, **kwargs):
            entered.set()
            if not release.wait(10): raise TimeoutError('fixture release timeout')
            return original(*args, **kwargs)
        def run():
            try: results.append(self.confirm(job, process))
            except Exception as error: errors.append(error)
        with patch.object(handoff, 'checked_checkpoint', side_effect=checking):
            thread = threading.Thread(target=run); thread.start()
            try:
                self.assertTrue(entered.wait(5)); started = time.monotonic()
                self.event('c', 'quota_limited'); done = self.finish(other, active)
                elapsed = time.monotonic() - started
                self.assertEqual(done['stop_reason'], 'authority_revoked'); self.assertLess(elapsed, 5)
                self.assertFalse(release.is_set())
                print(json.dumps({'stopped_validation_revocation': dict(elapsed_seconds=elapsed,
                    stop_reason=done['stop_reason'], file_work_still_blocked=True,
                    writer_stop_confirmed=done['writer_stop_confirmed'])}), flush=True)
            finally:
                release.set(); thread.join(15)
                other['registry'].stop('synthetic', active['invocation_id']); self.finish(other, active)
        self.assertFalse(thread.is_alive()); self.assertEqual(errors, []); self.assertEqual(len(results), 1)
        self.assertTrue(self.state()['worker_runtime']['groups']['Q2']['limited'])

    def test_late_bytes_still_require_final_checkpoint(self):
        job, process = self.stopped_job()
        (job['cwd']/'src/a/result.txt').write_text('late bytes')
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'workspace differs'): self.confirm(job, process)
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual((job['cwd']/'src/a/result.txt').read_text(), 'late bytes')

    def test_process_group_rechecked_after_file_validation(self):
        job, process = self.stopped_job(); original = os.killpg; calls = []
        def signal_group(pid, signal):
            if pid == process.pid and signal == 0:
                calls.append(pid)
                if len(calls) == 2: return None  # Inject a live/reused group at commit.
            return original(pid, signal)
        before = self.store.path.read_bytes()
        with patch.object(handoff.os, 'killpg', side_effect=signal_group):
            with self.assertRaisesRegex(ValueError, 'still has writers'): self.confirm(job, process)
        self.assertEqual(len(calls), 2); self.assertEqual(self.store.path.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
