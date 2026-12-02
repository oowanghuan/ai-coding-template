"""Trusted-observer integration fixtures, not native execution-domain admission."""
import hashlib
import json
import threading
import time
import unittest
from unittest.mock import patch

import test_preservation as fixtures
from framework.local import handoff
from framework.recovery.checkpoint import load_snapshot
from framework.local.storage import atomic_json, authority_lock


class ReconciliationTests(unittest.TestCase):
    for _name in ('setUp', 'initial', 'state', 'change', 'result', 'enable', 'event',
                  'claim', 'stop_owned', 'bound', 'start', 'finish', 'prepare_factory',
                  'bind', 'job', 'preserve', 'finished'):
        locals()[_name] = getattr(fixtures.PreservationTests, _name)
    del _name

    def setUp(self):
        fixtures.PreservationTests.setUp(self)
        # The preservation fixture edits this tracked file as well as src/a.
        # Declare that scope before claiming/binding, never widen a live grant.
        state = self.state()
        state['snapshot']['work_packages'][0]['allowed_paths'].append('src/base.txt')
        atomic_json(self.store.path, state)

    def controller(self, job, observer=None):
        from framework.adapters.reconciliation import RecoveryController
        return RecoveryController(job['executor'], observer=observer or self.observer)

    @staticmethod
    def observer(request):
        # Explicit synthetic domain observation; not inferred from child exit.
        from framework.local.storage import fingerprint
        return dict(format='provider-recovery-observation/1', request_sha256=fingerprint(request),
                    writers='sealed_and_stopped', external_effects='confirmed_absent',
                    evidence_ref='synthetic-domain-observation', evidence_sha256='a' * 64)

    def test_preserved_invocation_recovers_to_higher_fence_and_one_delivery(self):
        job, record = self.finished()
        first = self.preserve(job, record, remaining=['finish task'])
        controller = self.controller(job)
        result = controller.reconcile(invocation_id=record['invocation_id'], operation_id='reconcile')
        self.assertTrue(result['recovery_ready'])
        self.assertFalse(result['execution_authorized'])
        self.assertFalse(result['engineering_accepted'])
        final = load_snapshot(self.root / result['path'], result['manifest_sha256'])
        self.assertEqual(final['context']['unknown_operations'], [])
        old = load_snapshot(self.root / first['path'], first['manifest_sha256'])
        self.assertEqual(len(old['context']['unknown_operations']), 1)
        before = self.store.path.read_bytes()
        self.assertEqual(result, controller.reconcile(invocation_id=record['invocation_id'], operation_id='reconcile'))
        self.assertEqual(before, self.store.path.read_bytes())



        with self.assertRaises(ValueError): self.store.guard(job['authority'], 'principal-a')
        with self.assertRaises(ValueError): self.start(job, operation='restart')
        new = self.claim('c', wp='WP-A')
        self.assertGreater(new['token'], job['authority']['token'])
        handoff.prepare_handoff(self.root, new, 'principal-c', self.state()['revision'], 'takeover')
        target = self.root / self.state()['workspaces'][new['workspace_id']]['path']
        self.assertEqual((target / 'src/base.txt').read_text(), 'dirty tracked')
        self.assertEqual((target / 'src/a/new.txt').read_text(), 'unfinished untracked')
        payload = dict(new, path='src/a/new.txt', sha256=hashlib.sha256(b'unfinished untracked').hexdigest())
        delivered = self.change('submit', payload, actor='principal-c', op='deliver')
        self.assertFalse(delivered['operation']['result']['accepted'])
        before = self.store.path.read_bytes()
        replay = self.change('submit', payload, actor='principal-c', op='deliver')
        self.assertTrue(replay['replayed'])
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertEqual(len(self.state()['deliveries']), 1)
        with self.assertRaises(ValueError): self.change('submit', payload, actor='principal-c', op='another')
        # Lost-response reconciliation remains a receipt read after takeover.
        self.assertEqual(result, controller.reconcile(invocation_id=record['invocation_id'], operation_id='reconcile'))
        self.assertEqual(before, self.store.path.read_bytes())

        print(json.dumps({'provider_recovery': dict(old_token=job['authority']['token'],
            new_token=new['token'], old_checkpoint_unknown_count=1, final_checkpoint_unknown_count=0,
            delivery_count=len(self.state()['deliveries']), engineering_accepted=False,
            observation_level='synthetic_fixture', native_domain_stop_proven=False, provider_calls=0)}), flush=True)

    def prepared_recovery(self):
        job, record = self.finished()
        self.preserve(job, record, remaining=['finish task'])
        return job, record

    def recover(self, job, record, observer=None, operation='reconcile'):
        return self.controller(job, observer).reconcile(invocation_id=record['invocation_id'], operation_id=operation)

    def refused(self, job, record, observer=None):
        before = self.store.path.read_bytes()
        with self.assertRaises((ValueError, OSError)): self.recover(job, record, observer)
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertEqual(self.state()['workspaces'][job['authority']['workspace_id']]['state'], 'unknown')

    def test_default_or_raw_model_observation_cannot_construct_controller(self):
        from framework.adapters.reconciliation import RecoveryController
        job, record = self.prepared_recovery()
        for observer in (None, True, {}, self.observer({})):
            with self.subTest(observer=observer), self.assertRaises(ValueError):
                RecoveryController(job['executor'], observer=observer)
        self.assertNotEqual(job['registry'].describe('synthetic')['capabilities']['recovery'], 'supported')

    def test_main_process_exit_without_preservation_never_releases(self):
        job, record = self.finished()
        before = self.store.path.read_bytes()
        with self.assertRaises(ValueError): self.recover(job, record)
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertFalse((self.root / '.ai-org/checkpoints').exists())

    def test_unresolved_or_misbound_observations_preserve_unknown(self):
        job, record = self.prepared_recovery()
        variants = [('writers', 'main_process_exited'), ('writers', True),
                    ('external_effects', 'unknown'), ('external_effects', 'confirmed_applied'),
                    ('request_sha256', 'b' * 64), ('evidence_sha256', 'bad'),
                    ('evidence_ref', ''), ('format', 'provider-result/1')]
        for key, value in variants:
            def observe(request):
                result = self.observer(request); result[key] = value; return result
            with self.subTest(key=key, value=value): self.refused(job, record, observe)
        self.refused(job, record, lambda request: None)

    def test_observer_exception_preserves_original_unknown(self):
        job, record = self.prepared_recovery()
        def unavailable(request): raise OSError('domain evidence unavailable')
        self.refused(job, record, unavailable)

    def test_changed_durable_observation_does_not_commit_snapshot(self):
        job, record = self.prepared_recovery(); calls = []
        def changing(request):
            calls.append(request); result = self.observer(request)
            result['evidence_sha256'] = ('a' if len(calls) == 1 else 'b') * 64
            return result
        self.refused(job, record, changing)
        self.assertEqual(len(calls), 2)

    def test_additional_unknown_operation_is_not_erased(self):
        job, record = self.prepared_recovery()
        state = self.state()
        state['workspaces'][job['authority']['workspace_id']]['run']['unknown_operations'].append(
            dict(id='external-call', intent='original external key', reconciliation='query original key'))
        atomic_json(self.store.path, state)
        self.refused(job, record)

    def test_declared_external_effects_require_dedicated_reconciliation(self):
        state = self.state()
        state['snapshot']['work_packages'][0]['external_effects'] = ['remote-write']
        state['snapshot']['authorizations'][0]['external_effects'] = ['remote-write']
        atomic_json(self.store.path, state)
        job, record = self.prepared_recovery()
        self.refused(job, record)

    def test_lost_commit_response_replays_without_new_checkpoint_or_observer(self):
        job, record = self.prepared_recovery()
        def lost(path, value): atomic_json(path, value); raise OSError('lost response')
        with patch('framework.local.handoff.atomic_json', side_effect=lost):
            with self.assertRaises(OSError): self.recover(job, record)
        before = self.store.path.read_bytes()
        paths = set((self.root / '.ai-org/checkpoints').iterdir())
        def unavailable(request): raise AssertionError('receipt replay must not reobserve')
        result = self.recover(job, record, unavailable)
        self.assertTrue(result['recovery_ready'])
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertEqual(paths, set((self.root / '.ai-org/checkpoints').iterdir()))
        self.assertEqual(len([r for r in self.state()['operations'].values() if r['action'] == 'provider-reconcile']), 1)
        with self.assertRaises(ValueError): self.recover(job, record, operation='new-id')

    def test_tampered_final_artifact_refuses_receipt_replay(self):
        job, record = self.prepared_recovery(); result = self.recover(job, record)
        (self.root / result['path'] / 'data/src/a/new.txt').write_text('tampered')
        before = self.store.path.read_bytes()
        with self.assertRaises(ValueError): self.recover(job, record)
        self.assertEqual(before, self.store.path.read_bytes())

    def test_late_writer_after_final_capture_blocks_release(self):
        job, record = self.prepared_recovery(); calls = []
        def writer(request):
            calls.append(request)
            if len(calls) == 2: (job['cwd'] / 'src/a/new.txt').write_text('unsealed late writer')
            return self.observer(request)
        self.refused(job, record, writer)

    def test_same_task_metadata_change_during_observation_does_not_overwrite(self):
        job, record = self.prepared_recovery(); calls = []
        def changed(request):
            if not calls:
                with authority_lock(self.root):
                    state = self.store._read()
                    state['workspaces'][job['authority']['workspace_id']]['run']['extra_evidence'] = 'retain'
                    atomic_json(self.store.path, state)
            calls.append(request)
            return self.observer(request)
        with self.assertRaisesRegex(ValueError, 'state changed'): self.recover(job, record, changed)
        workspace = self.state()['workspaces'][job['authority']['workspace_id']]
        self.assertEqual(workspace['state'], 'unknown')
        self.assertEqual(workspace['run']['extra_evidence'], 'retain')

    def test_concurrent_same_workspace_recovery_fails_without_second_observation(self):
        job, record = self.prepared_recovery(); calls = []
        def observe(request):
            calls.append(request)
            with self.assertRaises(ValueError): self.recover(job, record)
            return self.observer(request)
        self.recover(job, record, observe)
        self.assertEqual(len(calls), 2)

    def test_slow_observer_keeps_other_worker_running_and_retains_heartbeat(self):
        from test_preservation_concurrency import PreservationConcurrencyTests
        job, record = self.prepared_recovery()
        other, active = PreservationConcurrencyTests.running_independent(self)
        calls = []
        def slow(request):
            if not calls:
                self.event('c', 'heartbeat'); time.sleep(3.2)
            calls.append(request)
            return self.observer(request)
        try:
            self.recover(job, record, slow)
            self.assertEqual(other['registry'].status('synthetic', active['invocation_id'])['state'], 'running')
            self.assertEqual(len(calls), 2)
        finally:
            other['registry'].stop('synthetic', active['invocation_id']); self.finish(other, active)

    def test_real_revocation_remains_timely_during_slow_capture(self):
        from test_preservation_concurrency import PreservationConcurrencyTests
        job, record = self.prepared_recovery()
        other, active = PreservationConcurrencyTests.running_independent(self)
        entered = threading.Event(); release = threading.Event(); errors = []; results = []
        original = handoff.create_snapshot
        def blocked(*args, **kwargs):
            entered.set()
            if not release.wait(12): raise TimeoutError('fixture release')
            return original(*args, **kwargs)
        def recover():
            try: results.append(self.recover(job, record))
            except Exception as error: errors.append(error)
        with patch.object(handoff, 'create_snapshot', side_effect=blocked):
            thread = threading.Thread(target=recover); thread.start()
            try:
                self.assertTrue(entered.wait(8)); started = time.monotonic()
                self.event('c', 'quota_limited'); done = self.finish(other, active)
                self.assertEqual(done['stop_reason'], 'authority_revoked')
                self.assertLess(time.monotonic() - started, 5)
                self.assertFalse(release.is_set())
            finally: release.set(); thread.join(15)
        self.assertFalse(thread.is_alive()); self.assertEqual(errors, []); self.assertEqual(len(results), 1)
        self.assertTrue(self.state()['worker_runtime']['groups']['Q2']['limited'])

    def test_store_identity_change_cannot_replay_old_receipt(self):
        job, record = self.prepared_recovery(); self.recover(job, record)
        state = self.state(); state['store_id'] = 'f' * 32; atomic_json(self.store.path, state)
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'Store identity changed'): self.recover(job, record)
        self.assertEqual(before, self.store.path.read_bytes())
