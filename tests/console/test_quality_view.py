"""Prepared, NOT_RUN quality-view tests; require a newly admitted boundary.

Reuse the existing real Git/Store/fixed-child document delivery and real capsule
fixtures. Reports below are explicitly hand-built fixture records, never actual
collector evidence or independent acceptance. These tests must not run under
the failed M5 profile. A future harness also supplies tests/local, worker_demo
and quality on sys.path. No new quality execution path is introduced.
"""
import base64
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import test_lite_delivery as journey
from framework.lite.console_quality import project_quality_view
from framework.lite.delivery import extract_document_delivery
from framework.lite.quality_handoff import prepare_quality_plan
from framework.quality.gate import canonical, digest
from scripts.run_worker_demo import make_quality_subject

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = b'Welcome to a project with an explicit delivery boundary.\n'


class QualityViewTests(unittest.TestCase):
    state = journey.DeliveryTests.state
    reset_before = journey.DeliveryTests.reset_before
    request = journey.DeliveryTests.request
    change = journey.DeliveryTests.change

    def setUp(self):
        journey.DeliveryTests.setUp(self)
        self.authority = self.state_path.read_bytes()
        self.project_id = self.state()['snapshot']['project']['id']
        captured = extract_document_delivery(self.root, self.export_request)
        exported = dict(format='lite-delivery-export/1', binding=captured['binding'],
            authority_sha256=captured['authority_sha256'],
            content_base64=base64.b64encode(captured['delivery_bytes']).decode(),
            evidence_level='synthetic_fixture', provider_live=False, engineering_accepted=False,
            acceptance_status='awaiting_independent_collector_and_gate', authority_written=False)
        self.trusted = self.root.parent / 'view-quality'; self.trusted.mkdir()
        scratch = self.root.parent / 'view-scratch'; scratch.mkdir()
        capsule = make_quality_subject(self.trusted, self.root.parent / 'view-git', captured)
        program = (ROOT / 'framework/quality/collector.py').read_bytes()
        (self.trusted / 'collector.py').write_bytes(program)
        oracle = dict(format='document-acceptance-oracle/1', wp_id=self.wp_id,
            wp_revision=captured['binding']['wp_revision'], criteria_ref='synthetic-independent-document-oracle',
            tests=[dict(id='document-acceptance', required=True, input='', expected_exit=0,
                        expected_stdout_sha256=digest(EXPECTED), timeout_seconds=5, skip_reason=None)])
        reviewed = dict(binding_sha256=digest((self.trusted / 'subject/delivery-binding.json').read_bytes()),
            capsule_sha256=digest(canonical(capsule)), oracle_sha256=digest(canonical(oracle)),
            collector_sha256=digest(program))
        plan = prepare_quality_plan(trusted_root=str(self.trusted), scratch_root=str(scratch),
            run_id='view-document-quality', capsule=capsule, oracle=oracle, reviewed=reviewed, python_version='3.9.6')
        self.artifacts = dict(export=canonical(exported), capsule=canonical(capsule), plan=canonical(plan),
            artifact=(self.trusted / 'subject/artifact.txt').read_bytes(),
            binding=(self.trusted / 'subject/delivery-binding.json').read_bytes(),
            checker=(self.trusted / 'subject/check.py').read_bytes())
        # Same synthetic report shape as tests/quality/test_gate.py, explicitly
        # NOT collector execution. A recorded pass must remain unverified.
        case = dict(id='document-acceptance', required=True, status='passed', exit_code=0, signal=None,
            timed_out=False, output_limit_exceeded=False, collection_error=None,
            command=['/usr/bin/python3', '-I', '-B', '-S', str(self.trusted / 'subject/check.py')],
            input_sha256=digest(b''), expected_exit=0, expected_stdout_sha256=digest(EXPECTED),
            stdout=dict(path='logs/document-acceptance.stdout', sha256=digest(EXPECTED), size=len(EXPECTED)),
            stderr=dict(path='logs/document-acceptance.stderr', sha256=digest(b''), size=0),
            policy_sha256=digest(b'synthetic-policy'), skip_reason=None,
            started_at='2026-12-05T00:00:01Z', finished_at='2026-12-05T00:00:02Z', pid=123,
            cwd=str(scratch / 'document-acceptance'))
        evidence = dict(format='quality-evidence/1', evidence_id=plan['run_id'], wp_id=self.wp_id,
            wp_revision=plan['wp_revision'], kind='document', subject=plan['subject'],
            plan_sha256=digest(self.artifacts['plan']), collector_sha256=plan['collector_sha256'],
            adapter='python-stdio/1', state='complete', started_at='2026-12-05T00:00:00Z',
            finished_at='2026-12-05T00:00:03Z', environment=plan['environment'], source_unchanged=True,
            cases=[case], counts=dict(passed=1, failed=0, skipped=0, not_run=0))
        trust = dict(format='quality-trust/1', runs={plan['run_id']: dict(root=plan['trusted_root'],
            plan_sha256=digest(self.artifacts['plan']), collector_sha256=plan['collector_sha256'],
            wp_id=plan['wp_id'], wp_revision=plan['wp_revision'], subject=plan['subject'])})
        self.artifacts.update(collector=canonical(evidence), trust=canonical(trust))
        self.reset_gate()
        self.pins = {name: digest(raw) for name, raw in self.artifacts.items()}

    def reset_gate(self, status='passed', reasons=None):
        plan = json.loads(self.artifacts['plan'])
        report = dict(format='quality-gate/1', status=status, reasons=[] if reasons is None else reasons,
            evidence_id=plan['run_id'], evidence_sha256=digest(self.artifacts['collector']),
            plan_sha256=digest(self.artifacts['plan']), trust_sha256=digest(self.artifacts['trust']),
            wp_id=plan['wp_id'], wp_revision=plan['wp_revision'], subject=plan['subject'])
        report['gate_id'] = digest(canonical(dict(expected_trust_sha256=digest(self.artifacts['trust']),
            requested_run_id=plan['run_id'], decision=report)))
        self.artifacts['gate'] = canonical(report)

    def view(self, **changes):
        args = dict(project_id=self.project_id, wp_id=self.wp_id,
            registration_request=self.export_request['registration'], authority_bytes=self.authority,
            original_delivery_requests=self.export_request, artifacts=self.artifacts, expected_hashes=self.pins)
        args.update(changes)
        return project_quality_view(**args)

    def test_actual_delivery_and_capsule_bind_without_acceptance_or_writes(self):
        before = {str(p): p.read_bytes() for p in self.root.parent.rglob('*') if p.is_file()}
        artifacts = copy.deepcopy(self.artifacts); requests = copy.deepcopy(self.export_request)
        result = self.view()
        self.assertEqual(result['project_id'], self.project_id)
        self.assertEqual(result['wp_id'], self.wp_id)
        self.assertEqual(result['submit_operation_id'], 'submit')
        self.assertEqual(result['stages']['gate']['reported_status'], 'passed')
        self.assertEqual(result['stages']['gate']['state'], 'recorded')
        self.assertTrue(all(value['verified'] is False for value in result['stages'].values()))
        self.assertEqual(result['engineering_acceptance'], 'not_verified')
        self.assertEqual(result['counts'], dict(passed=1, failed=0, skipped=0, not_run=0))
        self.assertIs(result['authority_written'], False)
        self.assertEqual(self.artifacts, artifacts); self.assertEqual(self.export_request, requests)
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.root.parent.rglob('*') if p.is_file()})

    def test_no_reports_or_delivery_requests_means_missing_not_zero_tests_or_accepted(self):
        result = self.view(artifacts={}, expected_hashes={}, original_delivery_requests=None)
        self.assertTrue(all(value['state'] == 'missing' for value in result['stages'].values()))
        self.assertIsNone(result['counts']); self.assertIsNone(result['submit_operation_id'])
        self.assertEqual(result['engineering_acceptance'], 'not_verified')
        result = self.view(original_delivery_requests=None)
        self.assertTrue(all(value['state'] == 'unverified' for value in result['stages'].values()))
        self.assertIsNone(result['counts'])

    def test_current_store_task_state_is_recorded_without_inferring_engineering_acceptance(self):
        state = json.loads(self.authority)
        next(w for w in state['snapshot']['work_packages'] if w['id'] == self.wp_id)['state'] = 'accepted'
        result = self.view(authority_bytes=canonical(state), artifacts={}, expected_hashes={})
        self.assertEqual(result['store_task_state'], 'accepted')
        self.assertEqual(result['engineering_acceptance'], 'not_verified')

    def test_missing_pins_remain_explicit_and_paired_self_hashes_are_not_review(self):
        result = self.view(expected_hashes={})
        self.assertTrue(all('caller_pin_missing' in value['reasons'] for value in result['stages'].values()))
        self.assertFalse(result['stages']['gate']['verified'])
        for name in self.artifacts:
            pins = dict(self.pins, **{name: '0' * 64})
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, '^quality_observation_invalid$'):
                self.view(expected_hashes=pins)

    def test_foreign_project_task_registration_and_original_operations_rejected(self):
        for changes in [dict(project_id='another-project'), dict(wp_id='WP-OTHER'),
                        dict(registration_request=dict(self.export_request['registration'], operation_id='other'))]:
            with self.subTest(changes=changes), self.assertRaises(ValueError): self.view(**changes)
        for name in ('registration', 'authorization', 'submission'):
            requests = copy.deepcopy(self.export_request); requests[name]['payload']['foreign'] = True
            with self.subTest(name=name), self.assertRaises(ValueError): self.view(original_delivery_requests=requests)

    def test_artifact_and_capsule_hash_conflicts_rejected_even_with_replacement_self_pin(self):
        for name in ('artifact', 'binding', 'checker'):
            artifacts = dict(self.artifacts, **{name: b'changed'})
            pins = dict(self.pins, **{name: digest(artifacts[name])})
            with self.subTest(name=name), self.assertRaises(ValueError): self.view(artifacts=artifacts, expected_hashes=pins)
        for field in ('commit', 'tree', 'manifest_sha256'):
            capsule = json.loads(self.artifacts['capsule']); capsule['subject'][field] = '0' * len(capsule['subject'][field])
            artifacts = dict(self.artifacts, capsule=canonical(capsule))
            with self.subTest(field=field), self.assertRaises(ValueError): self.view(artifacts=artifacts, expected_hashes={})

    def test_stale_authority_revision_source_and_submission_binding_rejected(self):
        for field, value in [('wp_id', 'WP-OTHER'), ('wp_revision', True), ('provenance', 'provider_live'),
                             ('submit_operation_id', 'different'), ('baseline_sha', '0' * 40), ('authority_sha256', '0' * 64)]:
            exported = json.loads(self.artifacts['export']); exported['binding'][field] = value
            artifacts = dict(self.artifacts, export=canonical(exported))
            with self.subTest(field=field), self.assertRaises(ValueError): self.view(artifacts=artifacts, expected_hashes={})
        state = json.loads(self.authority); state['revision'] += 1
        with self.assertRaises(ValueError): self.view(authority_bytes=canonical(state))

    def test_wrong_plan_report_run_subject_or_hash_cannot_be_attached_to_this_task(self):
        for name, field, value in [('plan', 'wp_id', 'WP-OTHER'), ('plan', 'subject', {}),
                ('collector', 'evidence_id', 'another-run'), ('collector', 'plan_sha256', '0' * 64),
                ('gate', 'evidence_id', 'another-run'), ('gate', 'evidence_sha256', '0' * 64),
                ('gate', 'gate_id', '0' * 64), ('gate', 'wp_revision', True)]:
            record = json.loads(self.artifacts[name]); record[field] = value
            artifacts = dict(self.artifacts, **{name: canonical(record)})
            pins = dict(self.pins, **{name: digest(artifacts[name])})
            with self.subTest(name=name, field=field), self.assertRaises(ValueError): self.view(artifacts=artifacts, expected_hashes=pins)

    def test_unknown_partial_collection_never_becomes_complete_or_zero_missing_tests(self):
        evidence = json.loads(self.artifacts['collector'])
        evidence.update(state='unknown', cases=[], source_unchanged=False,
                        counts=dict(passed=0, failed=0, skipped=0, not_run=0))
        self.artifacts['collector'] = canonical(evidence)
        self.reset_gate('unverifiable', ['receipt:unknown-outcome'])
        self.pins = {name: digest(raw) for name, raw in self.artifacts.items()}
        result = self.view()
        self.assertEqual(result['stages']['collector']['state'], 'unknown')
        self.assertEqual(result['stages']['gate']['reported_status'], 'unverifiable')
        self.assertFalse(result['stages']['collector']['verified'])
        self.assertEqual(result['engineering_acceptance'], 'not_verified')

    def test_malformed_counts_and_missing_dependency_do_not_make_a_verified_pass(self):
        evidence = json.loads(self.artifacts['collector']); evidence['counts']['passed'] = 99
        artifacts = dict(self.artifacts, collector=canonical(evidence))
        with self.assertRaises(ValueError): self.view(artifacts=artifacts, expected_hashes={})
        for missing in ('export', 'capsule', 'artifact', 'plan', 'collector', 'trust'):
            artifacts = {name: raw for name, raw in self.artifacts.items() if name != missing}
            result = self.view(artifacts=artifacts, expected_hashes={})
            self.assertEqual(result['stages']['gate']['state'], 'unverified')
            self.assertFalse(result['stages']['gate']['verified'])

    def test_diagnostics_paths_private_payloads_and_signatures_are_not_in_projection(self):
        self.reset_gate('failed', ['/private/secret/path: diagnostic with fixture-owner-decision'])
        self.pins = {name: digest(raw) for name, raw in self.artifacts.items()}
        result = self.view(); raw = json.dumps(result)
        for private in [str(self.root), str(self.trusted), '/private/secret/path',
                        'fixture-owner-decision', 'expected_stdout_sha256', 'command', 'signature']:
            self.assertNotIn(private, raw)
        self.assertEqual(result['stages']['gate']['reported_status'], 'failed')

    def test_bad_bytes_duplicate_keys_nonfinite_and_unexpected_configuration_rejected(self):
        for raw in [b'\xff', b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e9999}', b'null']:
            artifacts = dict(self.artifacts, plan=raw)
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, '^quality_observation_invalid$'):
                self.view(artifacts=artifacts, expected_hashes={})
        for artifacts in [dict(self.artifacts, root=b'/private'), dict(self.artifacts, artifact='not bytes'),
                          dict(self.artifacts, checker=b'x' * 65537)]:
            with self.assertRaises(ValueError): self.view(artifacts=artifacts, expected_hashes={})
        for name in ('export', 'capsule', 'trust'):
            artifacts = dict(self.artifacts, **{name: b'null'})
            with self.subTest(explicit_null=name), self.assertRaisesRegex(ValueError, '^quality_observation_invalid$'):
                self.view(artifacts=artifacts, expected_hashes={})

    def test_projection_does_not_construct_store_run_collector_or_gate(self):
        with patch('framework.local.store.Store', side_effect=AssertionError('no Store constructor')), \
             patch('framework.quality.collector.collect', side_effect=AssertionError('no collector')), \
             patch('framework.quality.gate.verify_bundle', side_effect=AssertionError('no Gate run')):
            self.assertEqual(self.view()['engineering_acceptance'], 'not_verified')


if __name__ == '__main__':
    unittest.main()
