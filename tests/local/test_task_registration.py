"""Planned task registration over real isolated Git/Store; no provider calls."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_lite_intake as fixture
from framework.local import intake
from framework.local.runner import prepare
from framework.local.store import Store


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires A01')
class RegistrationTests(unittest.TestCase):
    setUp = fixture.LiteIntakeTests.setUp
    draft = fixture.LiteIntakeTests.draft
    assert_unchanged = fixture.LiteIntakeTests.assert_unchanged

    def register(self, draft=None, operation='register-document', revision=None, actor='fixture-owner', fault=None):
        draft = self.draft() if draft is None else draft
        return Store(self.root).change('register-document-task', draft, actor,
            draft['context']['authority_revision'] if revision is None else revision, operation, fault=fault)

    def reset_before(self):
        self.before = self.state_path.read_bytes()
        self.mtime = self.state_path.stat().st_mtime_ns

    def test_register_preserves_blocked_planned_definition_and_all_existing_authority(self):
        draft = self.draft()
        before = Store(self.root).inspect()['state']
        result = self.register(draft)
        after = Store(self.root).inspect()['state']
        self.assertFalse(result['replayed'])
        self.assertEqual(after['snapshot']['work_packages'], before['snapshot']['work_packages'] + [draft['work_package']])
        self.assertEqual(after['revision'], before['revision'] + 1)
        for field in ('authorizations', 'workers', 'sessions', 'assignments', 'checkpoints'):
            self.assertEqual(after['snapshot'][field], before['snapshot'][field])
        for field in ('workspaces', 'tokens', 'deliveries'):
            self.assertEqual(after[field], before[field])
        self.assertEqual(result['operation']['result']['state'], 'planned')
        self.assertIs(result['operation']['result']['execution_authorized'], False)
        self.assertIsNone(after['snapshot']['work_packages'][-1]['authorization_ref'])
        self.assertTrue(after['snapshot']['work_packages'][-1]['blocking_conditions'])

    def test_same_operation_replays_before_stale_revision_and_does_not_recreate_task(self):
        draft = self.draft()
        first = self.register(draft)
        raw = self.state_path.read_bytes()
        second = self.register(draft)
        self.assertTrue(second['replayed'])
        self.assertEqual(first['operation'], second['operation'])
        self.assertEqual(raw, self.state_path.read_bytes())

    def test_commit_receipt_loss_reconciles_original_operation_once(self):
        draft = self.draft()
        def lose(phase):
            if phase == 'after_commit':
                raise RuntimeError('simulated receipt loss')
        with self.assertRaisesRegex(RuntimeError, 'receipt loss'):
            self.register(draft, fault=lose)
        raw = self.state_path.read_bytes()
        result = self.register(draft)
        self.assertTrue(result['replayed'])
        self.assertEqual(raw, self.state_path.read_bytes())

    def test_changed_intent_or_new_operation_cannot_duplicate_original_task(self):
        draft = self.draft()
        first = self.register(draft)
        raw = self.state_path.read_bytes()
        changed = copy.deepcopy(draft)
        changed['request']['goal'] = 'Different goal'
        with self.assertRaisesRegex(ValueError, 'different intent'):
            self.register(changed)
        with self.assertRaisesRegex(ValueError, 'already registered'):
            self.register(draft, operation='different-operation', revision=first['revision'])
        self.assertEqual(raw, self.state_path.read_bytes())

    def test_foreign_actor_and_stale_or_boolean_revision_rejected(self):
        draft = self.draft()
        for options in ({'actor': 'untrusted-worker'}, {'revision': 77}, {'revision': False}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.register(draft, **options)
            self.assert_unchanged()

    def test_tampered_definition_or_context_cannot_become_authority(self):
        draft = self.draft()
        for field, value in [('authorization_ref', 'forged'), ('state', 'ready'),
                             ('risk', 'low'), ('blocking_conditions', []), ('evidence_refs', ['forged'])]:
            changed = copy.deepcopy(draft)
            changed['work_package'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.register(changed)
        changed = copy.deepcopy(draft)
        changed['context']['project_id'] = 'another-project'
        with self.assertRaises(ValueError):
            self.register(changed)
        self.assert_unchanged()

    def test_dirty_tracked_and_existing_untracked_inputs_are_preview_only(self):
        (self.root / 'docs/welcome.md').write_text('Dirty local input\n')
        draft = self.draft()
        with self.assertRaisesRegex(ValueError, 'clean Git baseline'):
            self.register(draft)
        self.assertEqual((self.root / 'docs/welcome.md').read_text(), 'Dirty local input\n')
        request = copy.deepcopy(fixture.REQUEST)
        request['allowed_paths'] = ['docs/untracked.md']
        (self.root / 'docs/untracked.md').write_text('Untracked local input\n')
        with self.assertRaisesRegex(ValueError, 'clean Git baseline'):
            self.register(self.draft(request))
        self.assert_unchanged()

    def test_missing_target_is_allowed_without_creating_it(self):
        request = copy.deepcopy(fixture.REQUEST)
        request['allowed_paths'] = ['docs/new/leaf.md']
        draft = self.draft(request)
        self.register(draft)
        self.assertFalse((self.root / 'docs/new').exists())

    def test_staged_scope_change_is_not_ignored_when_worktree_matches_head(self):
        target = self.root / 'docs/welcome.md'
        original = target.read_bytes()
        target.write_text('staged change')
        fixture.git(self.root, 'add', '--', 'docs/welcome.md')
        target.write_bytes(original)
        draft = self.draft()
        with self.assertRaisesRegex(ValueError, 'clean Git baseline'):
            self.register(draft)
        self.assert_unchanged()

    def seed_unknown(self):
        state = Store(self.root).inspect()['state']
        snapshot = state['snapshot']
        wp = snapshot['work_packages'][0]
        wp['authorization_ref'] = 'auth-existing'
        snapshot['authorizations'] = [dict(id='auth-existing', issuer='fixture-owner', decision_ref='fixture-only',
            wp_refs=[wp['id']], role_refs=['role-owner'], environment_refs=['host-fixture'],
            allowed_paths=['docs/'], external_effects=[], state='granted', expires_at='2030-01-01T00:00:00Z')]
        snapshot['project']['budget'] = 'available'
        snapshot['providers'] = [dict(id='provider-fixture', adapter='synthetic')]
        snapshot['hosts'] = [dict(id='host-fixture', environment='synthetic-isolated')]
        snapshot['workers'] = [dict(id='worker-fixture', principal='fixture-worker', role_refs=['role-owner'],
            provider_ref='provider-fixture', host_ref='host-fixture', capabilities=['spec'], state='available',
            slots=1, quota='available', authorization_method='synthetic-no-credentials')]
        snapshot['sessions'] = [dict(id='session-fixture', worker_ref='worker-fixture', provider_ref='provider-fixture',
            host_ref='host-fixture', context_ref='fixture-only')]
        self.state_path.write_text(json.dumps(state))  # Test fixture only; not product registration.
        store = Store(self.root)
        credentials = store.change('claim', dict(wp_id=wp['id'], worker_id='worker-fixture',
            session_id='session-fixture', lease_seconds=300), 'fixture-worker', state['revision'], 'existing-claim')['operation']['result']
        prepare(self.root, credentials, 'fixture-worker', store.inspect()['state']['revision'], 'existing-prepare')
        store.workspace_phase(credentials, 'fixture-worker', 'prepared', 'unknown',
            run=dict(state='unknown', unknown_operations=['fixture-external-effect']))
        store.change('revoke', dict(assignment_id=credentials['assignment_id'], reason='fixture unknown outcome'),
            'fixture-owner', store.inspect()['state']['revision'], 'existing-revoke')
        self.reset_before()

    def test_new_task_identity_cannot_relabel_overlapping_unknown_effects(self):
        self.seed_unknown()
        draft = self.draft()
        with self.assertRaisesRegex(ValueError, 'unresolved scope'):
            self.register(draft)
        self.assert_unchanged()

    def test_unknown_effects_in_independent_scope_remain_unchanged(self):
        self.seed_unknown()
        state = json.loads(self.state_path.read_text())
        wp = state['snapshot']['work_packages'][0]
        wp['allowed_paths'] = ['docs/old/']
        state['snapshot']['assignments'][0]['allowed_paths'] = ['docs/old/']
        self.state_path.write_text(json.dumps(state))
        before = Store(self.root).inspect()['state']
        self.register(self.draft())
        after = Store(self.root).inspect()['state']
        self.assertEqual(after['workspaces'], before['workspaces'])
        self.assertEqual(after['snapshot']['assignments'], before['snapshot']['assignments'])

    def test_slow_validation_releases_authority_lock_and_same_revision_change_loses_cas(self):
        draft = self.draft()
        original = intake.plan_document_task
        invoked = [0]
        def concurrent(*args, **kwargs):
            result = original(*args, **kwargs)
            invoked[0] += 1
            if invoked[0] == 2:
                # Same-revision out-of-band fixture mutation probes the full CAS.
                import fcntl
                with (self.root / '.ai-org/lock').open('r+') as lock:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    state = json.loads(self.state_path.read_text())
                    state['snapshot']['project']['policy_revision'] = 'changed'
                    self.state_path.write_text(json.dumps(state))
            return result
        with patch.object(intake, 'plan_document_task', concurrent), self.assertRaises(ValueError):
            self.register(draft)
        self.assertTrue(invoked[0])
        self.assertEqual(Store(self.root).inspect()['state']['snapshot']['project']['policy_revision'], 'changed')
        self.assertEqual(len(Store(self.root).inspect()['state']['snapshot']['work_packages']), 1)

    def test_original_cli_exposes_registration_without_another_state_store(self):
        draft = self.draft()
        path = self.root.parent / 'draft.json'
        path.write_text(json.dumps(draft))
        completed = subprocess.run([sys.executable, '-B', '-S', str(fixture.ROOT / 'scripts/v4_local.py'),
            'register-document-task', '--root', str(self.root), '--actor', 'fixture-owner', '--input', str(path),
            '--expected-revision', str(draft['context']['authority_revision']), '--operation-id', 'cli-registration'],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout)['operation']['result']['state'], 'planned')

    def test_file_change_after_last_draft_read_is_rechecked_before_commit(self):
        draft = self.draft()
        original = intake.plan_document_task
        calls = [0]
        def changed(*args, **kwargs):
            result = original(*args, **kwargs)
            calls[0] += 1
            if calls[0] == 2:
                (self.root / 'docs/welcome.md').write_text('Late local edit\n')
            return result
        with patch.object(intake, 'plan_document_task', changed), self.assertRaisesRegex(ValueError, 'scope changed'):
            self.register(draft)
        self.assert_unchanged()

    def test_paused_project_cannot_register_but_unknown_budget_is_not_replenished(self):
        draft = self.draft()
        state = Store(self.root).inspect()['state']
        self.assertEqual(state['snapshot']['project']['budget'], 'unknown')
        state['snapshot']['project']['paused'] = True
        self.state_path.write_text(json.dumps(state))
        self.reset_before()
        with self.assertRaisesRegex(ValueError, 'project paused'):
            self.register(self.draft())
        self.assert_unchanged()

    def test_non_overlapping_revision_update_during_validation_is_not_overwritten(self):
        draft = self.draft()
        original = intake.plan_document_task
        calls = [0]
        def changed(*args, **kwargs):
            result = original(*args, **kwargs)
            calls[0] += 1
            if calls[0] == 2:
                state = json.loads(self.state_path.read_text())
                state['revision'] += 1
                state['snapshot']['project']['revision'] += 1
                self.state_path.write_text(json.dumps(state))
            return result
        with patch.object(intake, 'plan_document_task', changed), self.assertRaisesRegex(ValueError, 'revision conflict'):
            self.register(draft)
        state = Store(self.root).inspect()['state']
        self.assertEqual(state['revision'], draft['context']['authority_revision'] + 1)
        self.assertEqual(len(state['snapshot']['work_packages']), 1)


if __name__ == '__main__':
    unittest.main()
