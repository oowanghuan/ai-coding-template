"""Prepared, NOT RUN: trusted bootstrap tests for a future admitted boundary.

Requires the existing tests/worker_demo fixture on the reviewed harness path.
The environment variable alone is not an execution admission. All files, forks
and synthetic authority below belong only to the isolated fixture, never PMO.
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
from framework.lite.console_bootstrap import ConsoleBootstrap
from framework.local.storage import atomic_json, fingerprint
from framework.local.store import Store

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires independently admitted isolation; NOT RUN')
class ConsoleBootstrapTests(unittest.TestCase):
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
        self.artifacts = self.root.parent / 'trusted-original-inputs'
        self.artifacts.mkdir(mode=0o700)

    def bootstrap(self, fresh=False, **changes):
        args = dict(root=self.root, project_id=self.project, actor='fixture-owner',
            allowed_paths=['docs/welcome.md'], bootstrap_id='fixture-durable-console',
            artifact_root=self.artifacts, fresh=fresh)
        args.update(changes)
        controller = ConsoleBootstrap(**args)
        self.addCleanup(controller.close)
        return controller

    @staticmethod
    def confirm(controller, action):
        return controller.handle(action, dict(handle=controller.handle('describe', {})['handle'], confirm=True))

    def request(self, controller):
        inputs = controller.original_provenance()['inputs']
        draft = inputs['registration']['payload']
        return dict(operation_id='fixture-durable-grant', expected_revision=self.store.inspect()['state']['revision'],
            payload=dict(registration_operation_id=inputs['registration']['operation_id'], draft=draft,
                work_package_sha256=fingerprint(draft['work_package']), work_package_revision=0,
                decision_ref='synthetic-owner-decision:one-finite-document',
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=15)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                environment_refs=[self.host], confirmed_risk='medium'))

    def test_real_store_journey_reopens_exact_requests_without_worker_or_new_authority_store(self):
        with self.bootstrap(fresh=True) as controller:
            before = self.state_path.read_bytes()
            draft = controller.handle('draft', fixture.REQUEST)
            self.assertEqual(before, self.state_path.read_bytes())
            self.confirm(controller, 'register')
            request = self.request(controller)
            controller.provide_authorization(handle=draft['handle'], original_request=request)
            status = self.confirm(controller, 'authorize')
            original = controller.original_provenance()
            self.assertEqual(original['inputs']['authorization'], request)
            self.assertEqual(original['inputs']['attempted'], ['registration', 'authorization'])
            self.assertEqual(status['authorization']['receipt_status'], 'committed')
            self.assertEqual(status['execution_admission'], 'not_checked')
            self.assertFalse(status['worker_execution_supported'])
            self.assertEqual(status['task_state'], 'planned')
            self.assertEqual(self.store.inspect()['state']['snapshot']['assignments'], [])
            self.assertEqual(self.store.inspect()['state']['deliveries'], {})
            version_bytes = {p.name: p.read_bytes() for p in self.artifacts.glob('request-*.json')}
        before = self.state_path.read_bytes()
        with self.bootstrap() as restored:
            self.assertEqual(restored.original_provenance(), original)
            self.assertEqual(restored.handle('status', dict(handle=draft['handle'])), status)
            self.confirm(restored, 'register'); self.confirm(restored, 'authorize')
            self.assertEqual(restored.original_provenance(), original)
            self.assertEqual(before, self.state_path.read_bytes())
            self.assertEqual(version_bytes, {p.name: p.read_bytes() for p in self.artifacts.glob('request-*.json')})
            projection = json.dumps(restored.handle('describe', {}))
            for private in (str(self.artifacts), str(self.root), 'fixture-owner', 'synthetic-owner-decision'):
                self.assertNotIn(private, projection)

    def test_prewrite_repreview_is_append_only_and_old_handle_is_invalid(self):
        controller = self.bootstrap(fresh=True)
        first = controller.handle('draft', fixture.REQUEST)
        before = {p.name: p.read_bytes() for p in self.artifacts.glob('request-*.json')}
        second = controller.handle('draft', dict(fixture.REQUEST, goal='Refined document scope'))
        self.assertNotEqual(first['handle'], second['handle'])
        self.assertEqual(first['registration']['operation_id'], second['registration']['operation_id'])
        for name, raw in before.items(): self.assertEqual((self.artifacts / name).read_bytes(), raw)
        with self.assertRaises(ValueError): controller.handle('register', dict(handle=first['handle'], confirm=True))
        self.confirm(controller, 'register')
        with self.assertRaises(ValueError): controller.handle('draft', fixture.REQUEST)

    def test_lifecycle_lock_contends_and_close_preserves_lock_inode(self):
        first = self.bootstrap(fresh=True)
        lock = self.artifacts / 'lifecycle.lock'
        inode = lock.stat().st_ino
        with self.assertRaises(BlockingIOError): self.bootstrap()
        first.close(); first.close()
        self.assertEqual(lock.stat().st_ino, inode)
        with self.assertRaises(ValueError): first.handle('describe', {})
        with self.assertRaises(ValueError): first.original_provenance()
        with self.bootstrap() as second:
            self.assertIsNone(second.handle('describe', {})['handle'])
            self.assertEqual(lock.stat().st_ino, inode)

    def test_missing_history_is_not_fresh_and_fresh_never_overwrites_history(self):
        with self.assertRaises(FileNotFoundError): self.bootstrap()
        controller = self.bootstrap(fresh=True); controller.close()
        original = {p.name: p.read_bytes() for p in self.artifacts.iterdir()}
        with self.assertRaises(ValueError): self.bootstrap(fresh=True)
        self.assertEqual(original, {p.name: p.read_bytes() for p in self.artifacts.iterdir()})
        (self.artifacts / 'head.json').unlink()
        with self.assertRaises(FileNotFoundError): self.bootstrap()
        with self.assertRaises(ValueError): self.bootstrap(fresh=True)

    def test_recovery_rejects_missing_sequence_bad_hash_and_uncommitted_tail(self):
        controller = self.bootstrap(fresh=True)
        controller.handle('draft', fixture.REQUEST); controller.close()
        originals = {p.name: p.read_bytes() for p in self.artifacts.iterdir()}
        target = self.artifacts / 'request-00000001.json'
        target.unlink()
        with self.assertRaises(ValueError): self.bootstrap()
        target.write_bytes(originals[target.name]); target.chmod(0o600)
        raw = target.read_bytes(); target.write_bytes(raw.replace(b'console-flow-inputs/1', b'console-flow-inputs/2'))
        with self.assertRaises(ValueError): self.bootstrap()
        target.write_bytes(raw)
        extra = self.artifacts / 'request-00000003.json'; extra.write_text('{}\n'); extra.chmod(0o600)
        with self.assertRaises(ValueError): self.bootstrap()
        extra.unlink()
        pending = self.artifacts / '.pending-head-00000003.json'; pending.write_text('{}\n'); pending.chmod(0o600)
        with self.assertRaises(ValueError): self.bootstrap()
        self.assertTrue(pending.exists())

    def test_rolled_back_tip_cannot_hide_retained_later_version(self):
        controller = self.bootstrap(fresh=True)
        old_head = (self.artifacts / 'head.json').read_bytes()
        controller.handle('draft', fixture.REQUEST); controller.close()
        (self.artifacts / 'head.json').write_bytes(old_head)
        with self.assertRaises(ValueError): self.bootstrap()
        self.assertTrue((self.artifacts / 'request-00000002.json').exists())

    def test_symlink_hardlink_insecure_directory_and_project_artifacts_refused(self):
        inside = self.root / 'candidate-inputs'; inside.mkdir(mode=0o700)
        with self.assertRaises(ValueError): self.bootstrap(fresh=True, artifact_root=inside)
        self.artifacts.chmod(0o755)
        with self.assertRaises(ValueError): self.bootstrap(fresh=True)
        self.artifacts.chmod(0o700)
        linked = self.root.parent / 'linked-artifacts'; linked.symlink_to(self.artifacts, target_is_directory=True)
        with self.assertRaises(ValueError): self.bootstrap(fresh=True, artifact_root=linked)
        controller = self.bootstrap(fresh=True); controller.close()
        record = self.artifacts / 'request-00000001.json'
        hardlink = self.root.parent / 'linked-record'; os.link(record, hardlink)
        with self.assertRaises(ValueError): self.bootstrap()
        hardlink.unlink()
        original = record.read_bytes(); record.unlink()
        external = self.root.parent / 'outside-record'; external.write_bytes(original); external.chmod(0o600)
        record.symlink_to(external)
        with self.assertRaises(OSError): self.bootstrap()

    def test_directory_or_lock_inode_replacement_blocks_live_controller(self):
        controller = self.bootstrap(fresh=True)
        lock = self.artifacts / 'lifecycle.lock'; lock.rename(self.artifacts / 'old-lock')
        lock.touch(mode=0o600)
        with self.assertRaises(ValueError): controller.handle('describe', {})
        with self.assertRaises(ValueError): controller.original_provenance()
        controller.close()
        # A separate controller fixture tests directory identity, not lock recovery.
        other = self.root.parent / 'second-trusted-inputs'; other.mkdir(mode=0o700)
        second = self.bootstrap(fresh=True, artifact_root=other)
        moved = self.root.parent / 'moved-inputs'; other.rename(moved); other.mkdir(mode=0o700)
        with self.assertRaises(ValueError): second.handle('describe', {})

    def test_preserve_failure_retains_tail_and_never_reaches_store_change(self):
        controller = self.bootstrap(fresh=True); controller.handle('draft', fixture.REQUEST)
        before = self.state_path.read_bytes()
        with patch('framework.lite.console_bootstrap.os.rename', side_effect=OSError('synthetic head publication failure')):
            with patch.object(controller._flow.store, 'change') as mutation:
                with self.assertRaises(OSError): self.confirm(controller, 'register')
                mutation.assert_not_called()
        self.assertEqual(before, self.state_path.read_bytes())
        self.assertTrue(list(self.artifacts.glob('.pending-head-*.json')))
        controller.close()
        with self.assertRaises(ValueError): self.bootstrap()

    def test_complete_attempt_without_receipt_remains_blocked_after_reopen(self):
        controller = self.bootstrap(fresh=True)
        draft = controller.handle('draft', fixture.REQUEST)
        with patch.object(controller._flow.store, 'change', side_effect=RuntimeError('synthetic unknown operation')):
            with self.assertRaises(RuntimeError): self.confirm(controller, 'register')
        inputs = controller.original_provenance(); controller.close()
        with self.bootstrap() as restored:
            self.assertEqual(restored.original_provenance(), inputs)
            status = restored.handle('status', dict(handle=draft['handle']))
            self.assertEqual(status['registration']['status'], 'absent')
            self.assertTrue(status['reconciliation_required'])
            with patch.object(restored._flow.store, 'change') as mutation:
                with self.assertRaises(ValueError): self.confirm(restored, 'register')
                mutation.assert_not_called()
            with self.assertRaises(ValueError): restored.handle('draft', fixture.REQUEST)

    def test_final_directory_fsync_failure_never_writes_store_and_reopened_attempt_stays_blocked(self):
        controller = self.bootstrap(fresh=True); controller.handle('draft', fixture.REQUEST)
        before = self.state_path.read_bytes(); real = os.fsync; calls = []
        def fail_final(fd):
            calls.append(fd)
            if len(calls) == 5:
                self.assertEqual(fd, controller._directory_fd)
                raise OSError('synthetic final directory durability unknown')
            return real(fd)
        with patch('framework.lite.console_bootstrap.os.fsync', side_effect=fail_final):
            with patch.object(controller._flow.store, 'change') as mutation:
                with self.assertRaises(OSError): self.confirm(controller, 'register')
                mutation.assert_not_called()
        self.assertEqual(before, self.state_path.read_bytes())
        controller.close()
        with self.bootstrap() as restored:
            self.assertTrue(restored.handle('describe', {})['flow']['reconciliation_required'])
            with self.assertRaises(ValueError): self.confirm(restored, 'register')

    def test_noncanonical_or_duplicate_json_and_private_file_mode_are_refused(self):
        controller = self.bootstrap(fresh=True); controller.close()
        head = self.artifacts / 'head.json'; raw = head.read_bytes()
        for bad in [raw.replace(b'{', b'{"sequence":1,', 1), b' ' + raw,
                    b'{"format":"console-input-head/1","sequence":true,"sha256":"' + b'0' * 64 + b'"}\n']:
            head.write_bytes(bad)
            with self.assertRaises(ValueError): self.bootstrap()
        head.write_bytes(raw); head.chmod(0o644)
        with self.assertRaises(ValueError): self.bootstrap()
        head.chmod(0o600)
        with self.bootstrap() as restored:
            self.assertIsNone(restored.handle('describe', {})['handle'])

    def test_binding_mismatch_constructor_failure_releases_lock_without_rewriting_inputs(self):
        controller = self.bootstrap(fresh=True); original = controller.original_provenance(); controller.close()
        for changes in [dict(actor='another-owner'), dict(bootstrap_id='different-bootstrap'),
                        dict(project_id='different-project'), dict(allowed_paths=['docs/other.md'])]:
            with self.subTest(changes=changes), self.assertRaises(ValueError): self.bootstrap(**changes)
        with self.bootstrap() as restored:
            self.assertEqual(restored.original_provenance(), original)
            projection = restored.original_provenance(); projection['inputs']['binding']['actor'] = 'mutated-copy'
            self.assertEqual(restored.original_provenance(), original)

    @unittest.skipUnless(hasattr(os, 'fork'), 'POSIX cooperative lifecycle test')
    def test_fork_cannot_use_controller_and_child_close_does_not_unlock_parent(self):
        controller = self.bootstrap(fresh=True)
        pid = os.fork()
        if pid == 0:
            try:
                try:
                    controller.handle('describe', {})
                except ValueError:
                    pass
                else:
                    os._exit(11)
                controller.close()
                try:
                    self.bootstrap()
                except BlockingIOError:
                    os._exit(0)
                os._exit(12)
            except BaseException:
                os._exit(13)
        _, status = os.waitpid(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), 0)
        self.assertIsNone(controller.handle('describe', {})['handle'])
        with self.assertRaises(BlockingIOError): self.bootstrap()

    def test_successful_preservation_fsyncs_file_and_directory_before_true(self):
        controller = self.bootstrap(fresh=True)
        real = os.fsync; observed = []
        def fsync(fd):
            observed.append(fd == controller._directory_fd)
            return real(fd)
        with patch('framework.lite.console_bootstrap.os.fsync', side_effect=fsync):
            controller.handle('draft', fixture.REQUEST)
        self.assertGreaterEqual(sum(1 for directory in observed if directory), 3)
        self.assertGreaterEqual(sum(1 for directory in observed if not directory), 2)
        self.assertEqual(controller.original_provenance()['head']['sequence'], 2)
