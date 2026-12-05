"""Synthetic contract checks inside outer A01; no collector launch from tests."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from framework.lite.quality_handoff import prepare_quality_plan
from framework.quality import collector as contract
from scripts.run_worker_demo import make_quality_subject

ROOT = Path(__file__).resolve().parents[2]
# This oracle is specified independently, never obtained from submitted bytes.
EXPECTED = b'Welcome: the document describes an explicit acceptance boundary.\n'


def fixture(root, content=EXPECTED, wp_id='WP-DOC-quality-handoff'):
    trusted = root / 'quality'; trusted.mkdir()
    scratch = root / 'scratch'; scratch.mkdir()
    binding = dict(format='worker-delivery-binding/1', wp_id=wp_id, wp_revision=7,
        assignment_id='assignment-synthetic', worker_id='synthetic-document-worker',
        workspace_id='workspace-synthetic', epoch=1, token=1, path='docs/introduction.md',
        artifact_sha256=contract.digest(content), baseline_sha='a' * 40, authority_sha256='b' * 64,
        submit_operation_id='document-submit', submit_revision=12, provenance='synthetic_fixture', scope='document-artifact')
    capsule = make_quality_subject(trusted, root / 'git-capsule', dict(delivery_bytes=content, binding=binding))
    collector = (ROOT / 'framework/quality/collector.py').read_bytes()
    (trusted / 'collector.py').write_bytes(collector)
    oracle = dict(format='document-acceptance-oracle/1', wp_id=wp_id, wp_revision=7,
        criteria_ref='synthetic-independent-spec:document-boundary', tests=[dict(id='document-acceptance',
        required=True, input='', expected_exit=0, expected_stdout_sha256=contract.digest(EXPECTED),
        timeout_seconds=5, skip_reason=None)])
    reviewed = dict(binding_sha256=contract.digest((trusted / 'subject/delivery-binding.json').read_bytes()),
        capsule_sha256=contract.digest(contract.canonical(capsule)),
        oracle_sha256=contract.digest(contract.canonical(oracle)), collector_sha256=contract.digest(collector))
    return dict(trusted_root=str(trusted), scratch_root=str(scratch), run_id='document-quality',
        capsule=capsule, oracle=oracle, reviewed=reviewed, python_version='3.9.6')


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires A01')
class LiteQualityHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.args = fixture(self.root)

    def prepare(self, **updates):
        return prepare_quality_plan(**dict(self.args, **updates))

    def repin_oracle(self, oracle):
        return dict(self.args['reviewed'], oracle_sha256=contract.digest(contract.canonical(oracle)))

    def test_non_sample_plan_uses_real_git_capsule_and_preserves_inputs(self):
        before = {str(path): path.read_bytes() for path in self.root.rglob('*') if path.is_file()}
        plan = self.prepare()
        self.assertEqual(contract.validate(plan), plan)
        self.assertEqual(plan['wp_id'], 'WP-DOC-quality-handoff')
        self.assertEqual(plan['wp_revision'], 7)
        self.assertEqual(plan['subject'], self.args['capsule']['subject'])
        self.assertEqual(plan['tests'], self.args['oracle']['tests'])
        self.assertNotEqual(plan['subject']['commit'], 'a' * 40)
        self.assertEqual(before, {str(path): path.read_bytes() for path in self.root.rglob('*') if path.is_file()})
        self.assertNotIn('accepted', plan); self.assertNotIn('signature', plan)
        self.args['oracle']['tests'][0]['input'] = 'later caller mutation'
        self.args['capsule']['manifest']['artifact.txt']['sha256'] = '0' * 64
        self.assertEqual(plan['tests'][0]['input'], '')
        self.assertNotEqual(plan['manifest']['artifact.txt']['sha256'], '0' * 64)

    def test_altered_output_keeps_independent_oracle_for_gate_to_fail(self):
        other = self.root / 'negative'; other.mkdir()
        args = fixture(other, b'An altered artifact that does not meet the oracle.\n')
        plan = prepare_quality_plan(**args)
        self.assertEqual(plan['tests'][0]['expected_stdout_sha256'], contract.digest(EXPECTED))
        self.assertNotEqual(plan['manifest']['artifact.txt']['sha256'], plan['tests'][0]['expected_stdout_sha256'])

    def test_stale_capsule_and_exact_review_pins_rejected(self):
        for key in self.args['reviewed']:
            pins = dict(self.args['reviewed'], **{key: '0' * 64})
            with self.subTest(key=key), self.assertRaises(ValueError): self.prepare(reviewed=pins)
        for key in ('commit', 'tree', 'manifest_sha256'):
            capsule = copy.deepcopy(self.args['capsule']); capsule['subject'][key] = '0' * len(capsule['subject'][key])
            with self.subTest(subject=key), self.assertRaises(ValueError): self.prepare(capsule=capsule)

    def test_oracle_change_requires_independent_pin_and_same_reviewed_revision(self):
        for field, value in [('wp_id', 'WP-other'), ('wp_revision', 8), ('wp_revision', True)]:
            oracle = dict(self.args['oracle'], **{field: value})
            with self.subTest(field=field, pin='unchanged'), self.assertRaises(ValueError): self.prepare(oracle=oracle)
            with self.subTest(field=field, pin='changed'), self.assertRaises(ValueError):
                self.prepare(oracle=oracle, reviewed=self.repin_oracle(oracle))
        oracle = copy.deepcopy(self.args['oracle']); oracle['tests'][0]['expected_stdout_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'oracle'): self.prepare(oracle=oracle)

    def test_empty_optional_skipped_and_claimed_outcomes_rejected(self):
        variants = [[], [dict(self.args['oracle']['tests'][0], required=False)],
                    [dict(self.args['oracle']['tests'][0], skip_reason='not run')],
                    [dict(self.args['oracle']['tests'][0], status='unknown')],
                    [dict(self.args['oracle']['tests'][0], status='passed')]]
        for checks in variants:
            oracle = dict(self.args['oracle'], tests=checks)
            with self.subTest(checks=checks), self.assertRaises(ValueError):
                self.prepare(oracle=oracle, reviewed=self.repin_oracle(oracle))

    def test_actual_artifact_binding_collector_and_manifest_changes_rejected(self):
        trusted = Path(self.args['trusted_root'])
        for relative in ('subject/artifact.txt', 'subject/delivery-binding.json', 'subject/check.py', 'collector.py'):
            path = trusted / relative; original = path.read_bytes(); path.chmod(0o600); path.write_bytes(b'changed\n')
            with self.subTest(path=relative), self.assertRaises(ValueError): self.prepare()
            path.write_bytes(original)
        extra = trusted / 'subject/extra.txt'; extra.write_text('unmanifested')
        with self.assertRaises(ValueError): self.prepare()

    def test_links_and_overlapping_roots_rejected(self):
        path = Path(self.args['trusted_root']) / 'subject/artifact.txt'
        original = path.with_name('original'); path.rename(original); path.symlink_to(original)
        with self.assertRaises((ValueError, OSError)): self.prepare()
        path.unlink(); os.link(original, path)
        with self.assertRaises((ValueError, OSError)): self.prepare()
        path.unlink(); original.rename(path)
        with self.assertRaises(ValueError): self.prepare(scratch_root=self.args['trusted_root'])

    def test_git_objects_checked_even_if_unreviewed_caller_rehashes_metadata(self):
        capsule = copy.deepcopy(self.args['capsule']); capsule['commit_object'] += 'changed'
        reviewed = dict(self.args['reviewed'], capsule_sha256=contract.digest(contract.canonical(capsule)))
        with self.assertRaises(ValueError): self.prepare(capsule=capsule, reviewed=reviewed)

    def test_observed_source_changes_during_validation_rejected(self):
        validate = contract.validate; once = [False]
        def change(plan):
            result = validate(plan)
            if not once[0]:
                once[0] = True
                path = Path(self.args['trusted_root']) / 'subject/artifact.txt'; path.chmod(0o600); path.write_bytes(b'changed')
            return result
        with patch.object(contract, 'validate', side_effect=change), self.assertRaisesRegex(ValueError, 'changed'):
            self.prepare()
