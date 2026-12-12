"""Prepared, NOT RUN: owned Git/Store installation under a future reviewed domain.

The selector is not admission. No Ubuntu node, real native launcher, provider,
website or checker runs. Mock faults affect named persistence boundaries only;
positive paths use actual bootstrap.plan/apply, Git and ConsoleBootstrap.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from framework.lite import native_install as install
from framework.lite.native_task import PROFILE, REQUEST
from framework.local.storage import atomic_json, canonical
from framework.local.store import Store


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires independently admitted isolation; NOT RUN')
class NativeInstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve() / 'native'
        self.base.mkdir(mode=0o700)
        self.patch = patch.object(install, 'BASE', self.base)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.setup = dict(format='native-product-setup/1', operation_id='fixture-native-install',
            project_id=install.PROJECT_ID, actor='fixture-owner', task_profile=PROFILE,
            bootstrap_id=install.BOOTSTRAP_ID, baseline_time='2026-12-07T00:00:00Z',
            baseline_sha256=hashlib.sha256(install.README).hexdigest())
        self.raw = canonical(self.setup)
        self.pin = hashlib.sha256(self.raw).hexdigest()
        self.args = dict(original_setup_bytes=self.raw, expected_sha256=self.pin)

    def prepare(self):
        return install.prepare_native_install(**self.args)

    def apply(self, proposed=None):
        proposed = self.prepare() if proposed is None else proposed
        return install.apply_native_install(**self.args, plan_sha256=proposed['plan_sha256'])

    def open(self):
        app = install.open_native_app(**self.args)
        self.addCleanup(app.close)
        return app

    def records(self):
        return {str(p.relative_to(self.base)): p.read_bytes()
                for p in self.base.rglob('*') if p.is_file()}

    def test_prepare_real_git_and_original_plan_without_store_or_runtime_effect(self):
        (self.base / 'control').mkdir(mode=0o700)
        marker = self.base / 'control' / 'existing-original'
        marker.write_bytes(b'original protected control\n')
        proposed = self.prepare()
        self.assertEqual(proposed['mode'], 'import')
        self.assertEqual(proposed['target'], str(self.base / 'project'))
        self.assertFalse((self.base / 'project/.ai-org/state.json').exists())
        self.assertEqual(marker.read_bytes(), b'original protected control\n')
        prepared = json.loads((self.base / 'installation/prepared.json').read_bytes())
        self.assertRegex(prepared['baseline_sha'], r'^[0-9a-f]{40}$')
        self.assertEqual((self.base / 'project/README.md').read_bytes(), install.README)
        before = self.records()
        with patch.object(install.bootstrap, 'plan', side_effect=AssertionError('must not re-plan')):
            self.assertEqual(self.prepare(), proposed)
        self.assertEqual(self.records(), before)

    def test_apply_real_store_budget_unknown_no_worker_or_grant_and_exact_restore(self):
        proposed = self.prepare()
        result = self.apply(proposed)
        state = Store(self.base / 'project').inspect()['state']
        self.assertEqual(result['store_id'], state['store_id'])
        self.assertFalse(result['execution_authorized'])
        self.assertEqual(state['snapshot']['project']['budget'], 'unknown')
        for key in ('workers', 'sessions', 'authorizations', 'assignments'):
            self.assertEqual(state['snapshot'][key], [])
        self.assertEqual(state['operations'], {})
        before = self.records()
        with patch.object(install.bootstrap, 'apply', side_effect=AssertionError('must not re-apply')):
            self.assertEqual(self.apply(proposed), result)
        self.assertEqual(self.records(), before)

    def test_actual_native_app_opens_and_restores_original_draft_without_authority(self):
        self.apply()
        app = self.open()
        described = app.handle('describe', {})
        self.assertEqual(described['source'], 'native_task')
        self.assertEqual(described['fixed_request'], REQUEST)
        draft = app.handle('draft', copy.deepcopy(REQUEST))
        original = app.original_provenance()
        state = (self.base / 'project/.ai-org/state.json').read_bytes()
        app.close()
        restored = self.open()
        self.assertEqual(restored.original_provenance(), original)
        status = restored.handle('native-status', {'handle': draft['handle']})
        self.assertFalse(status['configured'])
        self.assertFalse(status['can_execute'])
        self.assertFalse(status['can_collect'])
        self.assertEqual((self.base / 'project/.ai-org/state.json').read_bytes(), state)

    def test_wrong_external_setup_pin_or_extra_path_has_no_owned_effect(self):
        with self.assertRaises(ValueError):
            install.prepare_native_install(original_setup_bytes=self.raw, expected_sha256='0' * 64)
        altered = dict(self.setup, root='/other/project')
        raw = canonical(altered)
        with self.assertRaises(ValueError):
            install.prepare_native_install(original_setup_bytes=raw, expected_sha256=hashlib.sha256(raw).hexdigest())
        self.assertEqual(list(self.base.iterdir()), [])

    def test_existing_project_or_provenance_is_not_an_empty_new_installation(self):
        for name in ('project', 'console-inputs'):
            with self.subTest(name=name):
                path = self.base / name
                path.mkdir(mode=0o700)
                try:
                    with self.assertRaises(ValueError):
                        self.prepare()
                    self.assertFalse((self.base / 'installation').exists())
                finally:
                    path.rmdir()

    def test_wrong_plan_pin_refused_before_apply_intent_or_store_write(self):
        self.prepare()
        before = self.records()
        with self.assertRaises(ValueError):
            install.apply_native_install(**self.args, plan_sha256='1' * 64)
        self.assertEqual(self.records(), before)
        self.assertFalse((self.base / 'project/.ai-org/state.json').exists())

    def test_git_timeout_preserves_partial_raw_and_never_restarts_prepare(self):
        failure = subprocess.TimeoutExpired(['/usr/bin/git'], 20, output=b'partial Git stdout\n', stderr=b'partial stderr\n')
        with patch.object(install.subprocess, 'run', side_effect=failure):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.prepare()
        folder = self.base / 'installation'
        self.assertEqual((folder / 'git-00.stdout').read_bytes(), b'partial Git stdout\n')
        self.assertEqual(json.loads((folder / 'git-00.result.json').read_bytes())['state'], 'unknown')
        before = self.records()
        with patch.object(install.subprocess, 'run', side_effect=AssertionError('unknown must not retry')):
            with self.assertRaises(ValueError):
                self.prepare()
        self.assertEqual(self.records(), before)

    def test_saved_plan_without_prepared_receipt_cannot_generate_another_plan(self):
        real = install._save
        def fail(path, raw):
            if path.name == 'prepared.json':
                raise OSError('lost preparation completion')
            return real(path, raw)
        with patch.object(install, '_save', side_effect=fail):
            with self.assertRaises(OSError):
                self.prepare()
        original = (self.base / 'installation/plan.json').read_bytes()
        with patch.object(install.bootstrap, 'plan', side_effect=AssertionError('no new identity')):
            with self.assertRaises(ValueError):
                self.prepare()
        self.assertEqual((self.base / 'installation/plan.json').read_bytes(), original)

    def test_apply_intent_failure_never_calls_store_installer(self):
        proposed = self.prepare()
        real = install._save
        def fail(path, raw):
            if path.name == 'apply-intent.json':
                raise OSError('intent not durable')
            return real(path, raw)
        with patch.object(install, '_save', side_effect=fail), patch.object(install.bootstrap, 'apply') as apply:
            with self.assertRaises(OSError):
                self.apply(proposed)
            apply.assert_not_called()
        self.assertFalse((self.base / 'project/.ai-org/state.json').exists())

    def test_interrupted_install_keeps_original_journal_and_blocks_reapply(self):
        proposed = self.prepare()
        original_apply = install.bootstrap.apply
        def fail(where):
            if where == 'journal_saved':
                raise OSError('installation interrupted')
        def interrupted(root, proposal, pin):
            return original_apply(root, proposal, pin, fault=fail)
        with patch.object(install.bootstrap, 'apply', side_effect=interrupted):
            with self.assertRaises(OSError):
                self.apply(proposed)
        journal = self.base / 'project/.ai-org/install-journal.json'
        raw = journal.read_bytes()
        self.assertEqual(json.loads(raw)['state'], 'preparing')
        with patch.object(install.bootstrap, 'apply', side_effect=AssertionError('no unknown retry')):
            with self.assertRaises((ValueError, OSError)):
                self.apply(proposed)
        self.assertEqual(journal.read_bytes(), raw)

    def test_lost_reply_after_commit_reconciles_original_receipt_without_apply(self):
        proposed = self.prepare()
        original_apply = install.bootstrap.apply
        def committed_then_lost(root, proposal, pin):
            original_apply(root, proposal, pin)
            raise OSError('lost committed reply')
        with patch.object(install.bootstrap, 'apply', side_effect=committed_then_lost):
            with self.assertRaises(OSError):
                self.apply(proposed)
        original_state = (self.base / 'project/.ai-org/state.json').read_bytes()
        with patch.object(install.bootstrap, 'apply', side_effect=AssertionError('read original only')):
            result = self.apply(proposed)
        self.assertEqual(result['installation_operation_id'], proposed['operation_id'])
        self.assertEqual((self.base / 'project/.ai-org/state.json').read_bytes(), original_state)

    def test_changed_store_before_completion_cannot_be_adopted_as_original_install(self):
        proposed = self.prepare()
        real = install._save
        def fail(path, raw):
            if path.name == 'installed.json':
                raise OSError('completion lost')
            return real(path, raw)
        with patch.object(install, '_save', side_effect=fail):
            with self.assertRaises(OSError):
                self.apply(proposed)
        path = self.base / 'project/.ai-org/state.json'
        state = json.loads(path.read_bytes())
        state['store_id'] = 'replacement-store'
        atomic_json(path, state)
        with self.assertRaises(ValueError):
            self.apply(proposed)
        self.assertFalse((self.base / 'installation/installed.json').exists())

    def test_restored_store_identity_and_original_setup_cannot_change(self):
        proposed = self.prepare()
        self.apply(proposed)
        altered = dict(self.setup, actor='another-owner')
        raw = canonical(altered)
        with self.assertRaises(ValueError):
            install.prepare_native_install(original_setup_bytes=raw, expected_sha256=hashlib.sha256(raw).hexdigest())
        path = self.base / 'project/.ai-org/state.json'
        state = json.loads(path.read_bytes())
        state['store_id'] = 'replacement-store'
        atomic_json(path, state)
        with self.assertRaises(ValueError):
            self.open()

    def test_linked_or_unknown_installation_records_are_not_accepted(self):
        self.prepare()
        folder = self.base / 'installation'
        path = folder / 'prepared.json'
        original = path.read_bytes()
        external = self.base / 'linked-prepared'
        external.write_bytes(original)
        path.unlink()
        path.symlink_to(external)
        with self.assertRaises(ValueError):
            self.prepare()
        path.unlink()
        os.link(external, path)
        with self.assertRaises(ValueError):
            self.prepare()
        path.unlink()
        os.mkfifo(path, 0o600)
        with self.assertRaises(ValueError):
            self.prepare()
        path.unlink()
        path.write_bytes(original)
        (folder / 'unknown-tail').write_bytes(b'unknown')
        with self.assertRaises(ValueError):
            self.prepare()

    def test_first_open_failure_never_retries_fresh_or_rebuilds_provenance(self):
        self.apply()
        with patch.object(install, 'NativeConsoleApp', side_effect=OSError('failed before bootstrap')):
            with self.assertRaises(OSError):
                self.open()
        self.assertTrue((self.base / 'installation/open-intent.json').exists())
        with self.assertRaises((ValueError, OSError)):
            self.open()
        self.assertFalse((self.base / 'console-inputs/binding.json').exists())

    def test_lifecycle_lock_excludes_second_install_caller_and_is_not_deleted(self):
        self.prepare()
        path = self.base / 'installation/lifecycle.lock'
        inode = path.stat().st_ino
        with install._locked():
            with self.assertRaises(BlockingIOError):
                self.prepare()
        self.assertEqual(path.stat().st_ino, inode)

    def test_changed_git_baseline_before_apply_preserves_original_plan_and_blocks(self):
        proposed = self.prepare()
        (self.base / 'project/README.md').write_bytes(b'unreviewed changed baseline\n')
        raw = (self.base / 'installation/plan.json').read_bytes()
        with self.assertRaises(ValueError):
            self.apply(proposed)
        self.assertEqual((self.base / 'installation/plan.json').read_bytes(), raw)
        self.assertFalse((self.base / 'project/.ai-org/state.json').exists())

    def test_missing_base_is_not_auto_created_and_linked_base_refused(self):
        missing = self.base / 'absent'
        with patch.object(install, 'BASE', missing):
            with self.assertRaises(OSError):
                self.prepare()
        self.assertFalse(missing.exists())
        link = self.base.parent / 'link'
        link.symlink_to(self.base, target_is_directory=True)
        with patch.object(install, 'BASE', link):
            with self.assertRaises(ValueError):
                self.prepare()
