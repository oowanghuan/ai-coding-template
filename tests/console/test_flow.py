"""Prepared SOURCE-ONLY tests; do not run until a reviewed boundary is restored.

Uses the existing real installed Git/Store fixture. No native worker, provider,
server or browser is launched. The environment flag alone is not admission.
The enclosing reviewed harness must also put tests/worker_demo on sys.path.
"""
import copy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import test_lite_intake as fixture
from framework.core.protocol import load_json
from framework.lite.console_flow import ConsoleFlow
from framework.local.storage import atomic_json, fingerprint
from framework.local.store import Store

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires reviewed isolation, currently blocked')
class ConsoleFlowTests(unittest.TestCase):
    def setUp(self):
        fixture.LiteIntakeTests.setUp(self)
        self.store = Store(self.root)
        state = self.store.inspect()['state']
        state['snapshot']['project']['budget'] = 'available'
        host = copy.deepcopy(load_json(ROOT / 'examples/protocol/in-progress.json')['hosts'][0])
        state['snapshot']['hosts'] = [host]
        atomic_json(self.state_path, state)
        self.host = host['id']
        self.project = state['snapshot']['project']['id']
        self.artifact = self.root.parent / 'original-inputs.json'
        self.versions = []
        self.flow = self.construct(fresh=True)

    def preserve(self, inputs):
        # Synthetic trusted controller storage, outside the fixture working tree.
        self.versions.append(copy.deepcopy(inputs))
        atomic_json(self.artifact, inputs)
        return True

    def construct(self, fresh=False, **changes):
        args = dict(root=self.root, project_id=self.project, actor='fixture-owner',
            allowed_paths=['docs/welcome.md'], bootstrap_id='fixture-console',
            original_inputs=None if fresh else json.loads(self.artifact.read_text()),
            preserve=self.preserve, fresh=fresh)
        args.update(changes)
        return ConsoleFlow(**args)

    def draft(self):
        return self.flow.handle('draft', copy.deepcopy(fixture.REQUEST))

    def confirm(self, action, flow=None):
        target = self.flow if flow is None else flow
        handle = target.handle('describe', {})['handle']
        return target.handle(action, dict(handle=handle, confirm=True))

    def grant(self):
        inputs = json.loads(self.artifact.read_text())
        draft = inputs['registration']['payload']
        state = self.store.inspect()['state']
        return dict(operation_id='fixture-original-approved-grant', expected_revision=state['revision'],
            payload=dict(registration_operation_id=inputs['registration']['operation_id'], draft=draft,
                work_package_sha256=fingerprint(draft['work_package']), work_package_revision=0,
                decision_ref='synthetic-owner-original-decision:bounded-document',
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=15)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                environment_refs=[self.host], confirmed_risk='medium'))

    def provide(self, request=None):
        self.flow.provide_authorization(handle=self.flow.handle('describe', {})['handle'],
            original_request=self.grant() if request is None else request)

    def test_real_draft_register_controller_grant_and_reopen_preserve_original_requests(self):
        initial = self.state_path.read_bytes()
        draft = self.draft()
        self.assertEqual(initial, self.state_path.read_bytes())
        self.assertEqual(draft['writable_phase'], 'register')
        registered = self.confirm('register')
        self.assertEqual(registered['registration']['status'], 'committed')
        self.assertEqual(registered['authorization']['input_available'], False)
        with self.assertRaises(ValueError): self.confirm('authorize')
        request = self.grant(); self.provide(request)
        authorized = self.confirm('authorize')
        self.assertEqual(authorized['authorization']['receipt_status'], 'committed')
        self.assertEqual(authorized['task_state'], 'planned')
        self.assertEqual(authorized['execution_admission'], 'not_checked')
        original = json.loads(self.artifact.read_text())
        self.assertEqual(original['authorization'], request)
        self.assertEqual(original['registration']['payload']['request'], fixture.intake.request_checked(fixture.REQUEST))
        state = self.store.inspect()['state']
        self.assertEqual(state['snapshot']['assignments'], [])
        self.assertEqual(state['deliveries'], {})
        before = self.state_path.read_bytes()
        restored = self.construct()
        self.assertEqual(restored.handle('status', {'handle': draft['handle']}), authorized)
        self.confirm('register', restored); self.confirm('authorize', restored)
        self.assertEqual(before, self.state_path.read_bytes())
        projection = json.dumps(authorized)
        for secret in (str(self.root), 'fixture-owner', 'synthetic-owner-original-decision', 'owner_principals'):
            self.assertNotIn(secret, projection)

    def test_exact_browser_allowlist_scope_and_confirmation(self):
        before = self.state_path.read_bytes()
        for field, value in [('actor', 'fixture-owner'), ('root', str(self.root)), ('shell', 'true'),
                             ('decision_ref', 'approve'), ('expires_at', '2099'), ('reviewed', {})]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.flow.handle('draft', dict(fixture.REQUEST, **{field: value}))
        for path in ['docs/other.md', '../welcome.md', '/tmp/welcome.md', 'docs/AGENTS.md']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.flow.handle('draft', dict(fixture.REQUEST, allowed_paths=[path]))
        draft = self.draft()
        for payload in [dict(handle=draft['handle'], confirm=1), dict(handle=draft['handle'], confirm=False),
                        dict(handle=draft['handle'], confirm=True, actor='fixture-owner')]:
            with self.assertRaises(ValueError): self.flow.handle('register', payload)
        for action in ['provide_authorization', 'change', 'claim', 'dispatch-next', '__dict__']:
            with self.assertRaises(ValueError): self.flow.handle(action, {})
        self.assertEqual(before, self.state_path.read_bytes())

    def test_predraft_edit_invalidates_old_handle_but_after_attempt_is_immutable(self):
        first = self.draft()
        second = self.flow.handle('draft', dict(fixture.REQUEST, goal='Updated document objective'))
        self.assertNotEqual(first['handle'], second['handle'])
        self.assertEqual(first['registration']['operation_id'], second['registration']['operation_id'])
        with self.assertRaises(ValueError): self.flow.handle('register', dict(handle=first['handle'], confirm=True))
        self.confirm('register')
        with self.assertRaises(ValueError): self.draft()
        self.assertEqual(self.flow.handle('describe', {})['handle'], second['handle'])

    def test_precommit_unknown_survives_restart_and_absence_does_not_allow_retry(self):
        draft = self.draft(); before = self.state_path.read_bytes()
        with patch.object(self.flow.store, 'change', side_effect=RuntimeError('unknown synthetic call')):
            with self.assertRaises(RuntimeError): self.confirm('register')
        restored = self.construct()
        status = restored.handle('status', dict(handle=draft['handle']))
        self.assertEqual(status['registration']['status'], 'absent')
        self.assertTrue(status['reconciliation_required'])
        self.assertEqual(status['writable_phase'], 'none')
        with patch.object(restored.store, 'change') as mutation:
            with self.assertRaises(ValueError): self.confirm('register', restored)
            mutation.assert_not_called()
        with self.assertRaises(ValueError): restored.handle('draft', fixture.REQUEST)
        self.assertEqual(before, self.state_path.read_bytes())

    def test_lost_response_after_commit_is_reconciled_from_original_receipt_without_repeat_write(self):
        draft = self.draft(); actual = self.flow.store.change
        def lost(*args, **kwargs):
            actual(*args, **kwargs)
            raise RuntimeError('synthetic lost response after commit')
        with patch.object(self.flow.store, 'change', side_effect=lost):
            with self.assertRaises(RuntimeError): self.confirm('register')
        original = json.loads(self.artifact.read_text())
        restored = self.construct()
        self.assertEqual(restored.handle('status', dict(handle=draft['handle']))['registration']['status'], 'committed')
        with patch.object(restored.store, 'change') as mutation:
            self.confirm('register', restored)
            mutation.assert_not_called()
        self.assertEqual(json.loads(self.artifact.read_text()), original)

    def test_unconfirmed_or_failed_durable_preservation_prevents_store_call(self):
        self.draft(); before = self.state_path.read_bytes()
        self.flow._preserve = lambda value: None
        with patch.object(self.flow.store, 'change') as mutation:
            with self.assertRaises(ValueError): self.confirm('register')
            mutation.assert_not_called()
        self.assertEqual(before, self.state_path.read_bytes())
        self.assertTrue(self.flow.handle('describe', {})['flow']['reconciliation_required'])

    def test_missing_inputs_foreign_bootstrap_scope_and_store_identity_refused(self):
        self.draft(); self.confirm('register')
        for args in [dict(original_inputs=None), dict(bootstrap_id='other'), dict(actor='worker'),
                     dict(project_id='other'), dict(allowed_paths=['docs/other.md'])]:
            with self.subTest(args=args), self.assertRaises(ValueError): self.construct(**args)
        with self.assertRaises(ValueError): self.construct(fresh=True)
        before = self.state_path.read_bytes()
        state = self.store.inspect()['state']; state['store_id'] = 'replacement-store'
        atomic_json(self.state_path, state)
        with self.assertRaises(ValueError): self.construct()
        self.assertNotEqual(before, self.state_path.read_bytes())

    def test_original_grant_draft_revision_expiry_and_no_auto_refresh(self):
        self.draft(); self.confirm('register'); request = self.grant()
        for key, value in [('work_package_sha256', '0' * 64), ('registration_operation_id', 'foreign')]:
            changed = copy.deepcopy(request); changed['payload'][key] = value
            with self.assertRaises(ValueError): self.provide(changed)
        with self.assertRaises(ValueError): self.provide(dict(request, expected_revision=0))
        expired = copy.deepcopy(request); expired['payload']['expires_at'] = '2000-01-01T00:00:00Z'
        self.provide(expired); before = self.state_path.read_bytes()
        with self.assertRaises(ValueError): self.confirm('authorize')
        self.assertEqual(before, self.state_path.read_bytes())
        restored = self.construct()
        self.assertTrue(restored.handle('describe', {})['flow']['reconciliation_required'])
        with self.assertRaises(ValueError): restored.provide_authorization(
            handle=restored.handle('describe', {})['handle'], original_request=request)
        self.assertEqual(json.loads(self.artifact.read_text())['authorization'], expired)

    def test_stale_cas_preserves_exact_attempt_and_does_not_replan(self):
        self.draft()
        state = self.store.inspect()['state']; state['revision'] += 1
        state['snapshot']['project']['revision'] += 1
        atomic_json(self.state_path, state)
        before = self.state_path.read_bytes()
        with self.assertRaises(ValueError): self.confirm('register')
        self.assertEqual(before, self.state_path.read_bytes())
        original = json.loads(self.artifact.read_text())
        self.assertEqual(original['registration']['expected_revision'], state['revision'] - 1)
        with self.assertRaises(ValueError): self.draft()

    def test_changed_original_receipt_is_conflict_not_a_new_operation(self):
        self.draft(); self.confirm('register')
        state = self.store.inspect()['state']
        operation = json.loads(self.artifact.read_text())['registration']['operation_id']
        state['operations'][operation]['intent'] = '0' * 64
        atomic_json(self.state_path, state)
        before = self.state_path.read_bytes()
        with self.assertRaises(ValueError): self.flow.handle('describe', {})
        self.assertEqual(before, self.state_path.read_bytes())

    def test_restore_cannot_refresh_original_approval_cas_or_weaken_receipt_result(self):
        self.draft(); self.confirm('register'); self.provide()
        original = json.loads(self.artifact.read_text())
        changed = copy.deepcopy(original)
        changed['authorization']['expected_revision'] += 1
        restored = self.construct(original_inputs=changed)
        with self.assertRaises(ValueError): restored.handle('describe', {})
        with patch.object(restored.store, 'change') as mutation:
            with self.assertRaises(ValueError): self.confirm('authorize', restored)
            mutation.assert_not_called()
        state = self.store.inspect()['state']
        state['operations'][original['registration']['operation_id']]['result']['worker_started'] = True
        atomic_json(self.state_path, state)
        with self.assertRaises(ValueError): self.flow.handle('describe', {})
