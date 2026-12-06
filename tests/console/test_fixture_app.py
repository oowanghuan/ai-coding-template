"""Prepared SOURCE ONLY assembled-app checks; no HTTP/browser/worker is run here.

The future exact isolated harness must opt in. Tests exercise real Git/bootstrap/
Store/provenance plus a transparent in-process session adapter, not a substitute
for the separate native-browser journey. Fault injection is explicitly labelled.
"""
import copy
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

from framework.lite import console_fixture_app as app
from framework.lite.console_bootstrap import ConsoleBootstrap
from framework.local.storage import fingerprint
from framework.local.store import Store

REQUEST = dict(goal='Write a welcoming synthetic introduction', allowed_paths=[app.OUTPUT],
    acceptance=dict(positive=['Describe the synthetic fixture'], negative=['Do not change executable files']))


def no_execution(invocation):
    raise RuntimeError('injected invocation failure; worker not launched')


class _Session:
    """Test-only original bootstrap delegation; no fake Store/result/controller."""
    def __init__(self, controller):
        self.controller = controller
        self.configurations = 0

    def describe(self):
        return self.controller.handle('describe', {})

    def original_provenance(self):
        return self.controller.original_provenance()

    def provide_authorization(self, **kwargs):
        return self.controller.provide_authorization(**kwargs)

    def enable_fixture_execution(self, *, handle):
        if handle != self.original_provenance()['inputs']['handle']:
            raise ValueError('test adapter handle differs')
        self.configurations += 1
        return self.controller.configure_fixture_execution(**copy.deepcopy(app.WORKER), invoke=no_execution)


@unittest.skipUnless(sys.platform == 'linux' and os.environ.get('V4_TEST_LINUX_CONSOLE_FIXTURE') == '1',
                     'requires exact independently reviewed fixture domain; selector is not admission')
class FixtureAppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve() / 'fixed-app'
        self.startup = app._initialize(self.base, True)
        self.root = self.base / 'project'
        self.store = Store(self.root)
        self.controller = None

    def open_controller(self, fresh=True):
        if self.controller is not None:
            self.controller.close()
        self.controller = ConsoleBootstrap(root=self.root, project_id=app.PROJECT, actor=app.OWNER,
            allowed_paths=[app.OUTPUT], bootstrap_id=app.BOOTSTRAP,
            artifact_root=self.base / 'original-inputs', fresh=fresh)
        self.addCleanup(self.controller.close)
        self.session = _Session(self.controller)
        self.application = app.SyntheticConsoleApp(self.session, self.startup, self.root)
        return self.controller

    def confirm(self, action):
        handle = self.controller.handle('describe', {})['handle']
        return self.controller.handle(action, dict(handle=handle, confirm=True))

    def register(self):
        self.controller.handle('draft', copy.deepcopy(REQUEST))
        return self.confirm('register')

    def bytes(self):
        return (self.root / '.ai-org/state.json').read_bytes()

    def test_installed_original_plan_and_worker_receipt_without_grant_or_execution(self):
        state = self.store.inspect()['state']
        proposed = app._read(self.base / 'installation-plan.json')
        initial = app.verify_plan(proposed, proposed['plan_sha256'])
        initial = app.strict_json(initial['.ai-org/state.json'])
        self.assertEqual(initial['snapshot']['project']['budget'], 'available')
        self.assertEqual(initial['operations'], {})
        self.assertEqual(initial['snapshot']['workers'], [])
        self.assertEqual(initial['snapshot']['authorizations'], [])
        self.assertEqual(set(state['operations']), {app.WORKER_OPERATION})
        receipt = state['operations'][app.WORKER_OPERATION]
        self.assertEqual(receipt['intent'], fingerprint(dict(action='register-worker', payload=app.RESOURCE, actor=app.OWNER)))
        self.assertEqual(receipt['revision'], 1)
        self.assertEqual(state['snapshot']['assignments'], [])
        self.assertEqual(state['snapshot']['authorizations'], [])
        self.assertEqual(state['deliveries'], {})
        self.assertEqual(state['snapshot']['workers'], [app.RESOURCE['worker']])
        self.assertFalse(self.startup['provider_live'])
        self.assertFalse(self.startup['engineering_accepted'])

    def test_clean_initialization_recovery_preserves_original_expiry_and_bytes(self):
        paths = [self.base / 'startup.json', self.base / 'installation-plan.json',
                 self.root / '.ai-org/state.json', self.root / '.ai-org/install-journal.json']
        before = {p: p.read_bytes() for p in paths}
        with patch.object(app, 'plan', side_effect=AssertionError('must not replan')), \
                patch.object(app, 'apply', side_effect=AssertionError('must not reinstall')):
            self.assertEqual(app._initialize(self.base, False), self.startup)
        self.assertEqual({p: p.read_bytes() for p in paths}, before)
        with self.assertRaises(FileExistsError):
            app._initialize(self.base, True)
        self.assertEqual({p: p.read_bytes() for p in paths}, before)

    def test_missing_installation_input_refused_without_repair(self):
        saved = self.base / 'installation-plan.json'
        saved.rename(self.base / 'retained-original-plan.json')
        before = self.bytes()
        with patch.object(app, 'plan', side_effect=AssertionError('no replacement')):
            with self.assertRaises(FileNotFoundError):
                app._initialize(self.base, False)
        self.assertEqual(before, self.bytes())
        self.assertFalse(saved.exists())

    def test_missing_boundary_has_no_initialization_effect(self):
        other = self.base.parent / 'must-not-create'
        with self.assertRaisesRegex(ValueError, 'actual admitted serving'):
            with app.open_synthetic_app(base=other, asset_root=self.base, serving_boundary=None, fresh=True):
                self.fail('unreachable')
        self.assertFalse(other.exists())

    def test_boundary_entry_failure_precedes_all_fixture_writes(self):
        class RejectedBoundary:
            def __enter__(self):
                raise RuntimeError('injected boundary rejection')
            def __exit__(self, *args):
                raise AssertionError('never entered')
        other = self.base.parent / 'must-not-create'
        with self.assertRaisesRegex(RuntimeError, 'boundary rejection'):
            with app.open_synthetic_app(base=other, asset_root=self.base,
                    serving_boundary=RejectedBoundary(), fresh=True):
                self.fail('unreachable')
        self.assertFalse(other.exists())

    def test_sync_only_supplies_original_request_then_binds_without_execution(self):
        self.open_controller()
        self.register()
        before = self.bytes()
        self.application._synchronize()
        original = self.controller.original_provenance()['inputs']
        request = original['authorization']
        self.assertEqual(request['operation_id'], app.GRANT_OPERATION)
        self.assertEqual(request['payload']['expires_at'], self.startup['expires_at'])
        self.assertEqual(request['payload']['decision_ref'], app.DECISION)
        self.assertEqual(request['expected_revision'], self.store.inspect()['state']['revision'])
        self.assertEqual(self.bytes(), before)
        self.application._synchronize()
        self.assertEqual(self.controller.original_provenance()['inputs'], original)
        self.confirm('authorize')
        granted = self.bytes()
        self.application._synchronize(); self.application._synchronize()
        self.assertEqual(self.session.configurations, 1)
        self.assertEqual(self.bytes(), granted)
        self.assertEqual(self.store.inspect()['state']['snapshot']['assignments'], [])
        self.assertEqual(self.controller.original_provenance()['execution']['operations'], [])

    def test_clean_restart_reuses_grant_without_renewal_or_new_operation(self):
        self.open_controller(); self.register(); self.application._synchronize()
        self.confirm('authorize'); self.application._synchronize()
        original = self.controller.original_provenance()
        before = self.bytes()
        self.open_controller(fresh=False)
        self.application._synchronize()
        self.assertEqual(self.controller.original_provenance(), original)
        self.assertEqual(self.bytes(), before)
        self.assertEqual(self.session.configurations, 1)

    def test_injected_registration_unknown_does_not_generate_authorization(self):
        self.open_controller()
        self.controller.handle('draft', copy.deepcopy(REQUEST))
        before = self.bytes()
        with patch.object(self.controller._flow.store, 'change', side_effect=RuntimeError('injected unknown')):
            with self.assertRaises(RuntimeError):
                self.confirm('register')
        original = self.controller.original_provenance()
        self.application._synchronize()
        self.assertIsNone(original['inputs']['authorization'])
        self.assertEqual(self.controller.original_provenance(), original)
        self.assertEqual(self.bytes(), before)
        self.open_controller(fresh=False); self.application._synchronize()
        self.assertEqual(self.controller.original_provenance(), original)
        self.assertEqual(self.session.configurations, 0)

    def test_injected_execution_unknown_survives_restart_without_callback_binding(self):
        self.open_controller(); self.register(); self.application._synchronize()
        self.confirm('authorize'); self.application._synchronize()
        with self.assertRaisesRegex(RuntimeError, 'injected invocation'):
            self.confirm('execute-fixture')
        original = self.controller.original_provenance()
        self.assertFalse(original['execution']['operations'][0]['observed'])
        before = self.bytes()
        self.open_controller(fresh=False); self.application._synchronize()
        self.assertEqual(self.session.configurations, 0)
        self.assertEqual(self.controller.original_provenance(), original)
        self.assertEqual(self.bytes(), before)

    def test_already_expired_original_decision_is_not_renewed(self):
        # A deliberately already-expired trusted synthetic startup input. Real
        # Store wall-clock validation is used; no mocked time or forged receipt.
        created = datetime.now(timezone.utc) - timedelta(minutes=30)
        stamp = lambda value: value.strftime('%Y-%m-%dT%H:%M:%SZ')
        self.startup = app._startup(self.base, stamp(created), stamp(created + timedelta(minutes=15)))
        self.open_controller(); self.register(); self.application._synchronize()
        original_request = copy.deepcopy(self.controller.original_provenance()['inputs']['authorization'])
        before = self.bytes()
        with self.assertRaisesRegex(ValueError, 'expired'):
            self.confirm('authorize')
        self.application._synchronize()
        self.assertEqual(self.bytes(), before)
        self.assertEqual(self.controller.original_provenance()['inputs']['authorization'], original_request)
        self.assertEqual(self.session.configurations, 0)

    def test_sync_failure_is_sticky_without_repeating_preservation(self):
        self.open_controller(); self.register()
        before = self.bytes()
        with patch.object(self.session, 'provide_authorization', side_effect=RuntimeError('injected persistence uncertainty')) as provide:
            with self.assertRaises(RuntimeError):
                self.application._synchronize()
            with self.assertRaisesRegex(ValueError, 'outcome unresolved'):
                self.application._synchronize()
        self.assertEqual(provide.call_count, 1)
        self.assertEqual(self.bytes(), before)


if __name__ == '__main__':
    unittest.main()
