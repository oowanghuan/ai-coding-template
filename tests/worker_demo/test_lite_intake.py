"""Real Git/installed-authority intake checks, run only within enclosing A01."""
import copy
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from framework.core.protocol import validate
from framework.local import intake
from framework.local.bootstrap import plan, apply
from framework.local.runner import git
from framework.local.store import Store, now

ROOT = Path(__file__).resolve().parents[2]
REQUEST = dict(goal='Write a welcoming introduction', allowed_paths=['docs/welcome.md'],
               acceptance=dict(positive=['Describe the project in one paragraph'],
                               negative=['Do not change any executable or configuration']))


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires reviewed A01')
class LiteIntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / 'project'
        self.root.mkdir()
        (self.root / 'docs').mkdir()
        (self.root / 'docs/welcome.md').write_text('Original welcome\n')
        git(self.root, 'init', '-q')
        git(self.root, 'add', '--', 'docs/welcome.md')
        git(self.root, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            '-c', 'commit.gpgsign=false', 'commit', '-qm', 'Fixture baseline')
        proposal = plan(self.root, 'import', 'lite-fixture', 'fixture-owner')
        apply(self.root, proposal, proposal['plan_sha256'])
        self.state_path = self.root / '.ai-org/state.json'
        self.before = self.state_path.read_bytes()
        self.mtime = self.state_path.stat().st_mtime_ns

    def draft(self, request=None):
        return intake.plan_document_task(self.root, REQUEST if request is None else request)

    def assert_unchanged(self):
        self.assertEqual(self.state_path.read_bytes(), self.before)
        self.assertEqual(self.state_path.stat().st_mtime_ns, self.mtime)

    def test_three_fields_generate_valid_planned_task_without_grant_or_state_write(self):
        draft = self.draft()
        self.assertEqual(draft, self.draft())
        wp = draft['work_package']
        self.assertEqual(wp['objective'], REQUEST['goal'])
        self.assertEqual(wp['allowed_paths'], ['docs/welcome.md'])
        self.assertEqual(wp['state'], 'planned')
        self.assertEqual(wp['kind'], 'spec')  # Existing protocol, not a new kind.
        self.assertEqual(wp['risk'], 'medium')
        self.assertEqual(draft['risk_assessment'], 'unconfirmed')
        self.assertEqual(wp['baseline_sha'], git(self.root, 'rev-parse', 'HEAD').decode().strip())
        for field in ('authorization_ref', 'assignment_ref', 'implementer', 'reviewer', 'acceptor', 'merger'):
            self.assertIsNone(wp[field], field)
        for field in ('execution_authorized', 'registered', 'authority_written', 'provider_live'):
            self.assertIs(draft[field], False)
        self.assertIsNone(draft['test_results'])
        self.assertEqual(draft['proposed_checks'][0]['argv'], ['git', 'diff', '--check'])
        self.assertEqual(draft['proposed_checks'][0]['status'], 'not_run')
        state = Store(self.root).inspect()['state']
        state['snapshot']['work_packages'].append(wp)
        self.assertEqual(validate(state['snapshot'], now()), [])
        self.assert_unchanged()

    def test_real_cli_needs_only_request_and_root(self):
        request = self.root.parent / 'request.json'
        request.write_text(json.dumps(REQUEST))
        completed = subprocess.run([sys.executable, '-B', '-S', str(ROOT / 'scripts/v4_lite_task.py'),
                                    '--root', str(self.root), '--request', str(request)],
                                   capture_output=True, text=True, timeout=20)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        output = json.loads(completed.stdout)
        self.assertEqual(output, self.draft())
        self.assert_unchanged()
        if os.environ.get('V4_LITE_INTAKE_EVIDENCE'):
            evidence = Path(os.environ['V4_LITE_INTAKE_EVIDENCE'])
            evidence.mkdir(parents=True, exist_ok=True)
            (evidence / 'request.json').write_text(json.dumps(REQUEST, indent=2) + '\n')
            (evidence / 'stdout.json').write_text(completed.stdout)
            (evidence / 'interaction.json').write_text(json.dumps(dict(
                observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                argv=completed.args, exit_code=completed.returncode, stderr=completed.stderr,
                user_fields=['goal', 'allowed_paths', 'acceptance'], confirmations=0,
                generated_project_files=output['operational_files_created'], authority_bytes_unchanged=True,
                provider_calls=0, worker_starts=0, accepted=False,
                scope='draft preparation only, not S12 completion'), indent=2) + '\n')

    def test_scope_escape_code_rules_and_directory_inputs_rejected(self):
        for relative in ('../docs/welcome.md', '/tmp/welcome.md', 'docs/../welcome.md',
                         'docs/', 'docs/*.md', 'docs/run.py', '.ai-org/state.json',
                         'docs/AGENTS.md', 'docs/CLAUDE.md', 'docs/SKILL.md', 'docs/.hidden/file.md'):
            with self.subTest(path=relative), self.assertRaises(ValueError):
                request = copy.deepcopy(REQUEST)
                request['allowed_paths'] = [relative]
                self.draft(request)
        self.assert_unchanged()

    def test_execution_authority_fields_cannot_be_smuggled_into_request(self):
        for field in ('authorization_ref', 'risk', 'command', 'external_effects', 'worker_id'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.draft(dict(REQUEST, **{field: 'granted'}))
        self.assert_unchanged()

    def test_actual_dirty_document_and_new_file_observed_without_fabricated_tests(self):
        target = self.root / 'docs/welcome.md'
        target.write_text('Actual dirty input\n')
        request = copy.deepcopy(REQUEST)
        request['allowed_paths'].append('docs/next.md')
        result = self.draft(request)
        scopes = {item['path']: item for item in result['context']['scope']}
        self.assertEqual(scopes['docs/welcome.md']['sha256'], hashlib.sha256(target.read_bytes()).hexdigest())
        self.assertIs(scopes['docs/next.md']['exists'], False)
        self.assertIsNone(scopes['docs/next.md']['sha256'])
        self.assertEqual(len(result['proposed_checks']), 2)
        self.assertIsNone(result['test_results'])
        self.assertEqual(target.read_text(), 'Actual dirty input\n')
        self.assert_unchanged()

    def test_symlink_hardlink_and_executable_document_refused(self):
        target = self.root / 'docs/welcome.md'
        original = target.read_bytes()
        other = self.root.parent / 'other.md'
        other.write_bytes(original)
        for kind in ('symlink', 'hardlink', 'executable'):
            with self.subTest(kind=kind):
                target.unlink()
                if kind == 'symlink':
                    target.symlink_to(other)
                elif kind == 'hardlink':
                    os.link(other, target)
                else:
                    target.write_bytes(original)
                    target.chmod(0o700)
                with self.assertRaises(ValueError):
                    self.draft()
        self.assert_unchanged()

    def test_unknown_installation_or_changed_guide_does_not_get_invented_pin(self):
        state = Store(self.root).inspect()['state']
        guide = self.root / state['snapshot']['work_packages'][0]['spec_refs'][0]['path']
        guide.write_text('Changed guide\n')
        with self.assertRaisesRegex(ValueError, 'not pinned'):
            self.draft()
        self.assert_unchanged()

    def test_same_revision_authority_change_during_read_is_detected(self):
        original = Store.inspect
        count = [0]
        def inspect(store, *args, **kwargs):
            value = original(store, *args, **kwargs)
            count[0] += 1
            if count[0] == 2:
                value['state']['snapshot']['project']['paused'] = True
            return value
        with patch.object(Store, 'inspect', inspect), self.assertRaisesRegex(ValueError, 'changed while drafting'):
            self.draft()
        self.assert_unchanged()

    def test_scope_changes_during_draft_are_detected(self):
        original = Store.inspect
        count = [0]
        def inspect(store, *args, **kwargs):
            value = original(store, *args, **kwargs)
            count[0] += 1
            if count[0] == 2:
                (self.root / 'docs/welcome.md').write_text('Changed during draft\n')
            return value
        with patch.object(Store, 'inspect', inspect), self.assertRaisesRegex(ValueError, 'scope changed'):
            self.draft()
        self.assert_unchanged()

    def test_malformed_request_is_rejected_without_project_mutation(self):
        invalid = [None, {}, dict(REQUEST, goal='  '), dict(REQUEST, allowed_paths=[]),
                   dict(REQUEST, allowed_paths=['docs/welcome.md', 'docs/welcome.md']),
                   dict(REQUEST, acceptance={'positive': [], 'negative': ['keep scope']}),
                   dict(REQUEST, acceptance={'positive': ['ok'], 'negative': ['same', 'same']})]
        for request in invalid:
            with self.subTest(request=request), self.assertRaises(ValueError):
                intake.plan_document_task(self.root, request)
        self.assert_unchanged()

    def test_missing_store_mutex_is_created_and_reported_separately_from_authority(self):
        lock = self.root / '.ai-org/lock'
        lock.unlink()
        result = self.draft()
        self.assertTrue(lock.is_file())
        self.assertEqual(result['operational_files_created'], ['.ai-org/lock'])
        self.assertIs(result['authority_written'], False)
        self.assert_unchanged()

    def test_template_authority_delivery_and_policy_claims_are_not_inherited(self):
        original = intake.load_json
        def tampered(field, value):
            def load(path):
                result = original(path)
                if Path(path).name == 'planned.json':
                    result['work_packages'][0][field] = value
                return result
            return load
        changes = [('implementer', 'fixture-owner'), ('evidence_refs', ['invented-evidence']),
                   ('review_refs', ['invented-review']), ('handoff_refs', ['invented-handoff']),
                   ('external_effects', ['publish']), ('submitted_sha', 'a' * 40), ('risk', 'high')]
        for field, value in changes:
            with self.subTest(field=field), patch.object(intake, 'load_json', tampered(field, value)), \
                    self.assertRaisesRegex(ValueError, 'draft template'):
                self.draft()
        self.assert_unchanged()

    def test_installation_journal_change_during_draft_is_detected(self):
        original = Store.inspect
        count = [0]
        def inspect(store, *args, **kwargs):
            value = original(store, *args, **kwargs)
            count[0] += 1
            if count[0] == 2:
                path = self.root / '.ai-org/install-journal.json'
                changed = json.loads(path.read_text())
                changed['guide'] = '.ai-org/changed-guide.md'
                path.write_text(json.dumps(changed))
            return value
        with patch.object(Store, 'inspect', inspect), self.assertRaisesRegex(ValueError, 'installation journal changed'):
            self.draft()
        self.assert_unchanged()

    def test_new_scope_parent_becoming_a_file_is_rejected(self):
        request = copy.deepcopy(REQUEST)
        request['allowed_paths'] = ['docs/new/leaf.md']
        original = Store.inspect
        count = [0]
        def inspect(store, *args, **kwargs):
            value = original(store, *args, **kwargs)
            count[0] += 1
            if count[0] == 2:
                (self.root / 'docs/new').write_text('not a directory')
            return value
        with patch.object(Store, 'inspect', inspect), self.assertRaisesRegex(ValueError, 'scope parent changed'):
            self.draft(request)
        self.assert_unchanged()


if __name__ == '__main__':
    unittest.main()
