"""Prepared NOT_RUN: synthetic authenticated review, not native OS admission.

The integration fixture uses real owned Git/Store/checkpoint and a fixed local
Python child only inside a future admitted container. Native original source
linkage/16 kernel records are explicitly mocked by the existing capture helper.
No service, cgroup, Codex, SSH, checker child or provider is executed. Select this
class explicitly; do not discover the imported capture fixture's tests again.
"""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_native_capture as captures
import test_native_user_service as services
from framework.adapters import native_service_recovery as product
from framework.adapters.reconciliation import RecoveryController
from framework.local.storage import canonical, fingerprint


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires exact isolated domain; NOT_RUN')
class NativeServiceRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.fixture = captures.NativeCaptureTests('test_actual_preservation_and_exact_eight_parser_inputs')
        self.fixture.setUp()
        self.addCleanup(self.cleanup_fixture)
        self.executor, self.record = self.fixture.finished()
        self.service, raw = services.service_fixture()
        source = self.fixture.source
        source['domain_raw'].update(raw)
        observation = product.checkpoint.strict_json(source['observation'])
        observation['format'] = 'native-cgroup-observation/2'
        observation['registration'].update(format='native-cgroup-registration/2', service=self.service)
        observation['registration_sha256'] = fingerprint(observation['registration'])
        observation['evidence_sha256'] = fingerprint({k:product.checkpoint.digest(v) for k,v in source['domain_raw'].items()})
        source['observation'] = canonical(observation)
        self.request, self.result = self.fixture.save(self.executor, self.record)
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.evidence = self.root/'retained'; self.evidence.mkdir()
        # Explicit fake independent review evidence. It is never a runtime GO.
        (self.evidence/'original-boundary.txt').write_bytes(b'SYNTHETIC policy review fixture, not OS proof')
        bridge = self.executor.reservations
        self.review = dict(format='native-service-recovery-boundary/1',
            decision='GO_EXACT_NATIVE_EXEC_RECOVERY_BOUNDARY', profile='ubuntu-expense-summary/1',
            store_id=bridge.store_id, launch_policy_sha256=fingerprint(product.launch_policy()),
            service_generation_sha256=fingerprint(self.service),
            implementation_sha256={name:product.checkpoint.digest(path.read_bytes()) for name,path in product.SOURCE_FILES.items()},
            claims=list(product.CLAIMS),
            evidence_sha256={'original-boundary.txt':product.checkpoint.digest((self.evidence/'original-boundary.txt').read_bytes())})
        self.review_path = self.root/'independent-review.json'
        self.write_review()

    def cleanup_fixture(self):
        self.assertTrue(self.fixture.doCleanups())

    def write_review(self):
        raw = canonical(self.review); self.review_path.write_bytes(raw)
        self.review_sha = product.checkpoint.digest(raw)

    def factory(self):
        return product.NativeServiceRecoveryFactory(review_path=self.review_path,
            review_sha256=self.review_sha, evidence_root=self.evidence)

    def observer(self):
        return self.factory().for_capture(self.executor, self.fixture.bridge, self.request, self.result)

    def test_original_request_observation_repeat_is_readonly_and_deterministic(self):
        observer = self.observer(); request = observer._originals()['request']
        before = self.fixture.state()
        first = observer(request); second = observer(copy.deepcopy(request))
        self.assertEqual(first, second)
        self.assertEqual(first['request_sha256'], fingerprint(request))
        self.assertEqual(first['writers'], 'sealed_and_stopped')
        self.assertEqual(self.fixture.state(), before)
        self.assertEqual(before['deliveries'], {})
        self.assertFalse(self.result['writer_stop_confirmed'])

    def test_original_recovery_controller_cas_and_historical_replay(self):
        # Synthetic external admission only; real existing Store/CAS path.
        observer = self.observer()
        controller = RecoveryController(self.executor, observer=observer)
        args = dict(invocation_id=self.request['invocation_id'], operation_id='recover-native-fixture')
        result = controller.reconcile(**args)
        self.assertTrue(result['writer_stop_confirmed'])
        self.assertFalse(result['execution_authorized'])
        self.assertFalse(result['engineering_accepted'])
        state = self.fixture.state()
        self.assertEqual(controller.reconcile(**args), result)
        self.assertEqual(self.fixture.state(), state)
        self.assertEqual(state['deliveries'], {})

    def test_wrong_request_identity_and_checkpoint_pin_refused(self):
        observer = self.observer(); request = observer._originals()['request']
        for key,value in (('invocation_id','inv-'+'0'*64), ('checkpoint_id','checkpoint-other'),
                          ('preservation_receipt_sha256','0'*64), ('intent_sha256','0'*64)):
            with self.subTest(key=key), self.assertRaises(ValueError): observer(dict(request, **{key:value}))

    def test_boundary_review_cannot_be_sandbox_or_source_only_go(self):
        for decision in ('GO_SANDBOX_CANARY', 'GO_SOURCE_ONLY', 'unknown'):
            self.review['decision'] = decision; self.write_review()
            with self.subTest(decision=decision), self.assertRaises(ValueError): self.factory()

    def test_each_required_boundary_obligation_is_required(self):
        original = self.review['claims'][:]
        for claim in original:
            self.review['claims'] = [x for x in original if x != claim]; self.write_review()
            with self.subTest(claim=claim), self.assertRaises(ValueError): self.factory()

    def test_review_raw_changed_without_external_pin_is_not_adopted(self):
        factory = self.factory(); self.review_path.write_bytes(self.review_path.read_bytes()+b' ')
        with self.assertRaises(ValueError): factory.for_capture(self.executor,self.fixture.bridge,self.request,self.result)

    def test_original_external_evidence_missing_changed_or_symlink_refused(self):
        factory = self.factory(); path = self.evidence/'original-boundary.txt'; raw = path.read_bytes()
        for state in ('missing','changed','symlink'):
            if path.exists() or path.is_symlink(): path.unlink()
            if state == 'changed': path.write_bytes(raw+b'!')
            if state == 'symlink': path.symlink_to(self.review_path)
            with self.subTest(state=state), self.assertRaises((ValueError,OSError)):
                factory.for_capture(self.executor,self.fixture.bridge,self.request,self.result)

    def test_source_drift_even_with_other_correct_review_fields_refused(self):
        self.review['implementation_sha256']['invocation.py'] = '0'*64; self.write_review()
        with self.assertRaises(ValueError): self.factory()

    def test_same_source_different_policy_or_service_generation_is_refused(self):
        for field in ('launch_policy_sha256','service_generation_sha256','store_id'):
            original = self.review[field]; self.review[field] = '0'*64; self.write_review()
            with self.subTest(field=field), self.assertRaises(ValueError): self.observer()
            self.review[field] = original

    def test_capture_partial_and_v1_observation_do_not_become_strong(self):
        with self.assertRaises(ValueError): self.factory().for_capture(self.executor,self.fixture.bridge,self.request,None)
        observed = product.checkpoint.strict_json(self.fixture.source['observation'])
        observed['format'] = 'native-cgroup-observation/1'
        self.fixture.source['observation'] = canonical(observed)
        with self.assertRaises(ValueError): self.observer()

    def test_changed_original_reservation_or_raw_domain_is_refused(self):
        observer = self.observer(); request = observer._originals()['request']
        source = self.fixture.source
        for kind,key in (('originals','launches.json'), ('domain_raw','removed')):
            original = source[kind][key]; source[kind][key] = original+b' '
            with self.subTest(kind=kind), self.assertRaises(ValueError): observer(request)
            source[kind][key] = original

    def test_changed_workspace_after_capture_is_not_sealed_by_review(self):
        observer = self.observer(); request = observer._originals()['request']
        (self.executor.cwd/'expense_summary.py').write_bytes(b'# changed after capture\n')
        with self.assertRaises(ValueError): observer(request)

    def test_changed_original_checkpoint_export_is_refused(self):
        observer = self.observer(); request = observer._originals()['request']
        exported = self.fixture.exports/self.result['relative_path']/'provenance/checkpoint/data/expense_summary.py'
        exported.unlink(); exported.write_bytes(b'# replacement\n')
        with self.assertRaises(ValueError): observer(request)

    def test_terminal_unknown_cannot_be_upgraded_by_boundary_review(self):
        with patch.object(self.executor,'status',return_value=dict(self.record,state='outcome_unknown')):
            with self.assertRaises(ValueError): self.observer()

    def test_external_review_changes_between_two_reads_refused(self):
        observer = self.observer(); request = observer._originals()['request']
        original = observer._originals; calls = []
        def read():
            value = original(); calls.append(True)
            if len(calls) == 1: self.review_path.write_bytes(self.review_path.read_bytes()+b' ')
            return value
        with patch.object(observer,'_originals',side_effect=read), self.assertRaises(ValueError): observer(request)

    def test_duplicate_review_key_and_relative_traversal_refused(self):
        self.review_path.write_bytes(b'{"format":"x","format":"y"}')
        self.review_sha = product.checkpoint.digest(self.review_path.read_bytes())
        with self.assertRaises(ValueError): self.factory()
        self.review['evidence_sha256'] = {'../independent-review.json':'0'*64}; self.write_review()
        with self.assertRaises(ValueError): self.factory()
