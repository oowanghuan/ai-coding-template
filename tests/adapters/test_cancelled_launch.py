"""Never-spawned recovery integration; no provider or native-domain admission."""
import copy
from contextlib import contextmanager
import json
import subprocess
import unittest
from unittest.mock import patch

import test_reconciliation as fixtures
from framework.adapters.cancelled_launch import CancelledLaunchObserver
from framework.adapters.invocation import ProcessExecutor
from framework.adapters.reconciliation import RecoveryController
from framework.local import handoff
from framework.local.launch_driver import atomic
from framework.recovery.checkpoint import load_snapshot


class CancelledLaunchTests(unittest.TestCase):
    for _name in ('setUp', 'initial', 'state', 'change', 'result', 'enable', 'event',
                  'claim', 'stop_owned', 'bound', 'start', 'finish', 'prepare_factory',
                  'bind', 'job', 'preserve', 'finished'):
        locals()[_name] = getattr(fixtures.ReconciliationTests, _name)
    del _name

    @contextmanager
    def intercept_launch(self, job, error):
        # Popen is a shared module symbol: retain real A01 Git operations and
        # intercept only this exact executor argv, never all subprocesses.
        original = subprocess.Popen; attempts = []
        def launch(argv, *args, **kwargs):
            if tuple(argv) == job['executor'].argv:
                attempts.append(tuple(argv)); raise error
            return original(argv, *args, **kwargs)
        with patch('framework.adapters.invocation.subprocess.Popen', side_effect=launch):
            yield attempts

    def cancelled(self):
        job = self.job(); executor = job['executor']; authorize = executor.authorize; calls = []
        def deny_second(authority, proposal):
            calls.append(True)
            return authorize(authority, proposal) if len(calls) == 1 else False
        executor.authorize = deny_second
        with self.intercept_launch(job, AssertionError('cancelled invocation must never spawn')) as attempts:
            record = self.start(job)
        self.assertEqual(attempts, [])
        self.assertEqual(record['state'], 'outcome_unknown')
        self.assertIs(record['pre_spawn_cancellation']['launch_attempted'], False)
        return job, record

    def prepared(self):
        job, record = self.cancelled()
        receipt = self.preserve(job, record, remaining=['execute the task'])
        return job, record, receipt

    def recover(self, job, record, observer=None):
        controller = RecoveryController(job['executor'], observer=observer or CancelledLaunchObserver(job['executor']))
        return controller.reconcile(invocation_id=record['invocation_id'], operation_id='cancelled-reconcile')

    def refused(self, job, record):
        before = self.store.path.read_bytes()
        with self.assertRaises((ValueError, OSError)): self.recover(job, record)
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertEqual(self.state()['workspaces'][job['authority']['workspace_id']]['state'], 'unknown')

    def test_cancelled_empty_domain_recovers_and_original_unknown_is_preserved(self):
        job, record, preserved = self.prepared()
        journal = job['executor']._path(record['invocation_id']); journal_before = journal.read_bytes()
        reservation = job['executor'].reservations.root/'launches.json'; reservation_before = reservation.read_bytes()
        result = self.recover(job, record)
        self.assertTrue(result['recovery_ready']); self.assertFalse(result['execution_authorized'])
        self.assertFalse(result['engineering_accepted'])
        prior = load_snapshot(self.root/preserved['path'], preserved['manifest_sha256'])
        final = load_snapshot(self.root/result['path'], result['manifest_sha256'])
        self.assertEqual(len(prior['context']['unknown_operations']), 1)
        self.assertEqual(final['context']['unknown_operations'], [])
        self.assertEqual(journal.read_bytes(), journal_before)
        self.assertEqual(reservation.read_bytes(), reservation_before)
        before = self.store.path.read_bytes()
        self.assertEqual(self.recover(job, record), result)
        self.assertEqual(before, self.store.path.read_bytes())
        with self.intercept_launch(job, AssertionError('no retry')) as attempts:
            self.assertEqual(self.start(job)['pre_spawn_cancellation'], record['pre_spawn_cancellation'])
            with self.assertRaises(ValueError): self.start(job, operation='new-launch-id')
        self.assertEqual(attempts, [])
        successor = self.claim('c', wp='WP-A')
        self.assertGreater(successor['token'], job['authority']['token'])
        handoff.prepare_handoff(self.root, successor, 'principal-c', self.state()['revision'], 'cancelled-takeover')
        self.assertTrue(self.state()['workspaces'][successor['workspace_id']]['restored'])
        print(json.dumps({'cancelled_launch_recovery': dict(spawn_calls=0,
            old_checkpoint_unknown_count=1, final_checkpoint_unknown_count=0,
            higher_fence=True, original_journal_preserved=True, reservation_preserved=True,
            native_writer_stop_proven=False, engineering_accepted=False)}), flush=True)

    def test_fresh_executor_reads_durable_receipt_without_process_handle(self):
        job, record, _ = self.prepared(); old = job['executor']
        fresh = ProcessExecutor(selection=old.selection, argv=old.argv, cwd=old.cwd,
            environment=old.environment, journal_root=old.root, pinned_files=old.pins,
            authorize=old.authorize, launch_reservations=old.reservations)
        self.assertEqual(fresh._live, {})
        result = self.recover(job, record, CancelledLaunchObserver(fresh))
        self.assertTrue(result['recovery_ready'])

    def test_legacy_reason_without_new_cancellation_receipt_remains_unknown(self):
        job, record, _ = self.prepared(); path = job['executor']._path(record['invocation_id'])
        saved = json.loads(path.read_text()); saved.pop('pre_spawn_cancellation'); atomic(path, saved)
        self.refused(job, record)

    def test_attempted_spawn_exception_has_no_cancellation_receipt(self):
        job = self.job()
        with self.intercept_launch(job, OSError('ambiguous launch')) as attempts:
            record = self.start(job)
        self.assertEqual(len(attempts), 1)
        self.assertNotIn('pre_spawn_cancellation', record)
        self.preserve(job, record)
        self.refused(job, record)

    def test_missing_or_conflicting_reservation_cannot_prove_empty_domain(self):
        job, record, _ = self.prepared(); path = job['executor'].reservations.root/'launches.json'
        saved = json.loads(path.read_text())
        for mutation in ('absent', 'duplicate', 'other-binding'):
            changed = copy.deepcopy(saved)
            if mutation == 'absent': changed['intents'] = []
            elif mutation == 'duplicate': changed['intents'].append(copy.deepcopy(changed['intents'][0]))
            else: changed['intents'][0]['binding_sha256'] = 'b'*64
            atomic(path, changed)
            with self.subTest(mutation=mutation): self.refused(job, record)

    def test_changed_cancellation_identity_or_attempted_flag_is_rejected(self):
        job, record, _ = self.prepared(); path = job['executor']._path(record['invocation_id'])
        saved = json.loads(path.read_text())
        for field, value in [('invocation_id', 'inv-other'), ('binding_sha256', 'b'*64),
                             ('intent_sha256', 'b'*64), ('launch_attempted', True),
                             ('launch_attempted', 0)]:
            changed = copy.deepcopy(saved); changed['pre_spawn_cancellation'][field] = value; atomic(path, changed)
            with self.subTest(field=field, value=value): self.refused(job, record)

    def test_lost_cancellation_write_does_not_guess_from_original_intent(self):
        job = self.job(); calls = []
        def authorize(a, p): calls.append(True); return len(calls) == 1
        job['executor'].authorize = authorize
        original = atomic
        def lose(path, value):
            if 'pre_spawn_cancellation' in value: raise OSError('cancellation write not durable')
            original(path, value)
        with patch('framework.adapters.invocation.atomic', side_effect=lose), \
                self.intercept_launch(job, AssertionError('no spawn')):
            with self.assertRaises(OSError): self.start(job)
        identity = next(job['executor'].root.glob('inv-*.json')).stem
        record = job['executor'].status(invocation_id=identity)
        self.assertNotIn('pre_spawn_cancellation', record)
        self.preserve(job, record)
        self.refused(job, record)

    def test_cancelled_receipt_from_other_invocation_is_not_reusable(self):
        job, record, _ = self.prepared(); observer = CancelledLaunchObserver(job['executor'])
        def shifted(request):
            request['authority']['token'] += 1
            return observer(request)
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'binding mismatch'): self.recover(job, record, shifted)
        self.assertEqual(before, self.store.path.read_bytes())


if __name__ == '__main__': unittest.main(verbosity=2)
