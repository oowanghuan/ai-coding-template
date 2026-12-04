"""Actual Lite CLI integration and refusal tests, only within enclosing A01."""
import base64
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import test_lite_delivery as journey
from framework.quality import collector as contract
from framework.local.storage import atomic_json
from scripts.run_worker_demo import make_quality_subject

ROOT = Path(__file__).resolve().parents[2]
# Independent acceptance specification, never read back from a delivered file.
EXPECTED = b'Welcome to a project with an explicit delivery boundary.\n'


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires A01')
class LiteQualityCLITests(unittest.TestCase):
    state = journey.DeliveryTests.state
    reset_before = journey.DeliveryTests.reset_before
    request = journey.DeliveryTests.request
    change = journey.DeliveryTests.change

    def cli(self, action, payload, expected=0):
        self.calls += 1
        path = self.root.parent / ('cli-input-' + str(self.calls) + '.json')
        path.write_text(json.dumps(payload))
        raw = path.read_bytes()
        argv = [sys.executable, '-B', '-S', str(ROOT / 'scripts/v4_lite.py'), action,
                '--root', str(self.root), '--input', str(path)]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertEqual(path.read_bytes(), raw)
        self.interactions.append(dict(argv=argv, input=payload, input_sha256=contract.digest(raw),
            exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr))
        if expected:
            self.assertEqual(result.stdout, '')
            self.assertIn('error', json.loads(result.stderr))
            return None
        return json.loads(result.stdout)

    def setUp(self):
        journey.DeliveryTests.setUp(self)
        self.calls = 0; self.interactions = []
        exported = self.cli('export-delivery', self.export_request)
        self.exported = exported
        trusted = self.root.parent / 'quality'; trusted.mkdir()
        scratch = self.root.parent / 'scratch'; scratch.mkdir()
        extracted = dict(delivery_bytes=base64.b64decode(exported['content_base64']), binding=exported['binding'])
        capsule = make_quality_subject(trusted, self.root.parent / 'git-capsule', extracted)
        collector = (ROOT / 'framework/quality/collector.py').read_bytes(); (trusted / 'collector.py').write_bytes(collector)
        oracle = dict(format='document-acceptance-oracle/1', wp_id=exported['binding']['wp_id'],
            wp_revision=exported['binding']['wp_revision'], criteria_ref='synthetic-independent-spec:welcome-document',
            tests=[dict(id='document-acceptance', required=True, input='', expected_exit=0,
                expected_stdout_sha256=contract.digest(EXPECTED), timeout_seconds=5, skip_reason=None)])
        reviewed = dict(binding_sha256=contract.digest((trusted / 'subject/delivery-binding.json').read_bytes()),
            capsule_sha256=contract.digest(contract.canonical(capsule)), oracle_sha256=contract.digest(contract.canonical(oracle)),
            collector_sha256=contract.digest(collector))
        self.quality = dict(trusted_root=str(trusted), scratch_root=str(scratch), run_id='cli-document-quality',
            capsule=capsule, oracle=oracle, reviewed=reviewed, python_version='3.9.6')
        self.quality_request = dict(format='lite-quality-request/1', delivery=self.export_request, quality=self.quality)

    def test_actual_export_then_prepare_cli_preserves_original_receipts_and_authority(self):
        before = self.state_path.read_bytes()
        output = self.cli('prepare-quality', self.quality_request)
        self.assertEqual(contract.validate(output), output)
        self.assertEqual(output['format'], 'quality-plan/1')
        self.assertEqual(output['wp_id'], self.wp_id)
        self.assertEqual(output['subject'], self.quality['capsule']['subject'])
        self.assertEqual(output['tests'], self.quality['oracle']['tests'])
        self.assertEqual(before, self.state_path.read_bytes())
        self.assertEqual(self.quality_request['delivery']['submission']['operation_id'], 'submit')
        self.assertNotIn('accepted', output)

    def test_wrong_capsule_even_with_self_consistent_replacement_pins_is_rejected(self):
        request = copy.deepcopy(self.quality_request)
        binding = dict(self.exported['binding'], submit_operation_id='different-submit')
        trusted = self.root.parent / 'wrong-quality'; trusted.mkdir()
        capsule = make_quality_subject(trusted, self.root.parent / 'wrong-git', dict(
            delivery_bytes=base64.b64decode(self.exported['content_base64']), binding=binding))
        (trusted / 'collector.py').write_bytes((Path(self.quality['trusted_root']) / 'collector.py').read_bytes())
        request['quality'].update(trusted_root=str(trusted), capsule=capsule)
        request['quality']['reviewed'].update(binding_sha256=contract.digest((trusted / 'subject/delivery-binding.json').read_bytes()),
            capsule_sha256=contract.digest(contract.canonical(capsule)))
        self.cli('prepare-quality', request, expected=2)

    def test_changed_oracle_and_wrong_capsule_pin_rejected(self):
        for field in ('oracle', 'capsule'):
            request = copy.deepcopy(self.quality_request)
            if field == 'oracle': request['quality']['oracle']['tests'][0]['expected_stdout_sha256'] = '0' * 64
            else: request['quality']['capsule']['subject']['commit'] = '0' * 40
            with self.subTest(field=field): self.cli('prepare-quality', request, expected=2)

    def test_each_stale_original_receipt_is_rejected(self):
        original = self.state()
        for name, operation in [('registration', 'registered'), ('authorization', 'authorized'), ('submission', 'submit')]:
            state = copy.deepcopy(original); state['operations'][operation]['intent'] = '0' * 64
            atomic_json(self.state_path, state)
            with self.subTest(name=name): self.cli('prepare-quality', self.quality_request, expected=2)
        atomic_json(self.state_path, original)
        for name in ('registration', 'authorization', 'submission'):
            request = copy.deepcopy(self.quality_request); request['delivery'][name]['payload']['changed'] = True
            with self.subTest(payload=name): self.cli('prepare-quality', request, expected=2)

    def test_strict_input_format_and_extra_authority_fields_refused(self):
        variants = [dict(self.quality_request, format='other'), dict(self.quality_request, accepted=True),
            dict(self.quality_request, quality=dict(self.quality, run_command=['ignored']))]
        for request in variants:
            self.cli('prepare-quality', request, expected=2)
        path = self.root.parent / 'duplicate.json'; path.write_text('{"format":1,"format":2}')
        result = subprocess.run([sys.executable, '-B', '-S', str(ROOT / 'scripts/v4_lite.py'), 'prepare-quality',
            '--root', str(self.root), '--input', str(path)], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 2); self.assertIn('duplicate JSON key', result.stderr)

    def test_help_describes_both_commands_and_provenance(self):
        result = subprocess.run([sys.executable, '-B', '-S', str(ROOT / 'scripts/v4_lite.py'), '--help'],
            capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0)
        self.assertIn('prepare-quality', result.stdout); self.assertIn('export-delivery', result.stdout)
        self.assertIn('Preserve the input file', result.stdout.replace('\n', ' '))
