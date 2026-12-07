"""Prepared fake Store/Executor wiring only. No provider, fork or cgroup calls."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from framework.adapters import native_cgroup as domain
from framework.lite import console_native as native
from framework.lite.native_task import PATHS, PROMPT


class NativeCgroupCompositionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.project = base / 'project'
        self.project.mkdir()
        self.work = self.project / '.ai-org' / 'workspaces' / 'workspace-1'
        self.work.mkdir(parents=True)
        self.protected = base / 'protected'
        for relative in ('control', 'invocations', 'reservations', 'domain'):
            (self.protected / relative).mkdir(parents=True)
        for name, value in {'BASE':self.protected, 'CONFIG':self.protected/'control/launch.json',
                            'WRAPPER':self.protected/'control/native_cgroup.py',
                            'REVIEW':self.protected/'control/launch-review.json'}.items():
            manager = patch.object(domain, name, value)
            manager.start()
            self.addCleanup(manager.stop)
        domain.REVIEW.write_bytes(b'synthetic external review, NOT actual admission')
        self.deployment = dict(operation_id='original-launch', parent_identity={'device':1,'inode':2},
            wrapper_sha256='3' * 64, review_sha256=domain.sha(domain.REVIEW.read_bytes()))
        self.authority = dict(assignment_id='assignment-1',workspace_id='workspace-1',epoch=1,token=2)
        self.state = dict(workspaces={'workspace-1':{'id':'workspace-1'}}, snapshot=dict(
            assignments=[dict(id='assignment-1',wp_ref='WP-NATIVE',worker_ref='worker-1',workspace_id='workspace-1',
                              base_sha='4'*40,allowed_paths=list(PATHS))],
            workers=[dict(id='worker-1',host_ref='ubuntu-host')],
            work_packages=[dict(id='WP-NATIVE',kind='code',allowed_paths=list(PATHS),external_effects=[],authorization_ref='grant-1')],
            authorizations=[dict(id='grant-1',expires_at='2030-01-01T00:00:00Z')]))

    def launcher(self):
        return native.UbuntuNativeLauncher.from_cgroup_deployment(project_root=self.project,
            host_id='ubuntu-host',selection={'adapter_id':'codex','agent_tool':'codex','model':None},deployment=self.deployment)

    def bind(self, launcher):
        with patch.object(native, 'Store') as store, patch.object(native, 'verify_workspace', return_value=self.work), \
                patch.object(native, 'StoreBinding') as reservation, patch.object(native, 'ProcessExecutor') as executor:
            store.return_value.inspect.return_value = {'state':self.state}
            result = launcher.bind(authority=self.authority, actor='worker-principal')
            self.assertIs(result, executor.return_value)
            return executor.call_args.kwargs, reservation.call_args.kwargs

    def test_trusted_composition_does_not_create_launch_registration(self):
        launcher = self.launcher()
        self.assertFalse(domain.CONFIG.exists())
        self.assertEqual(launcher.cgroup_deployment, self.deployment)
        self.assertEqual(list((self.protected/'domain').iterdir()), [])

    def test_original_assignment_binds_existing_executor_and_finite_expiry(self):
        args, reservation = self.bind(self.launcher())
        raw = domain.CONFIG.read_bytes()
        config = domain.strict_json(raw)
        self.assertEqual(config['authority'], self.authority)
        self.assertEqual(config['expires_at'], self.state['snapshot']['authorizations'][0]['expires_at'])
        self.assertEqual(config['prompt_sha256'], domain.sha(PROMPT.encode()))
        self.assertEqual(args['argv'], domain.executor_configuration(raw)['argv'])
        self.assertEqual(args['pinned_files'][str(domain.CONFIG)], domain.sha(raw))
        self.assertEqual(reservation['authority'], self.authority)
        self.assertEqual(args['cwd'], self.work)

    def test_restore_identical_bytes_does_not_renew_or_rewrite(self):
        launcher = self.launcher()
        self.bind(launcher)
        before = domain.CONFIG.read_bytes()
        with patch.object(domain, 'save_new', side_effect=AssertionError('rewrite')):
            self.bind(launcher)
        self.assertEqual(domain.CONFIG.read_bytes(), before)

    def test_changed_expiry_does_not_replace_original_registration(self):
        launcher = self.launcher()
        self.bind(launcher)
        before = domain.CONFIG.read_bytes()
        self.state['snapshot']['authorizations'][0]['expires_at'] = '2030-01-01T00:01:00Z'
        with self.assertRaises(ValueError): self.bind(launcher)
        self.assertEqual(domain.CONFIG.read_bytes(), before)

    def test_document_scope_cannot_register_coding_boundary(self):
        self.state['snapshot']['work_packages'][0]['allowed_paths'] = ['docs/']
        with self.assertRaises(ValueError): self.bind(self.launcher())
        self.assertFalse(domain.CONFIG.exists())

    def test_expired_original_request_cannot_create_registration(self):
        self.state['snapshot']['authorizations'][0]['expires_at'] = '2000-01-01T00:00:00Z'
        with self.assertRaises(ValueError): self.bind(self.launcher())
        self.assertFalse(domain.CONFIG.exists())

    def test_wrong_external_review_does_not_create_registration(self):
        launcher = self.launcher()
        domain.REVIEW.write_bytes(b'changed review')
        with self.assertRaises(ValueError): self.bind(launcher)
        self.assertFalse(domain.CONFIG.exists())

    def test_untrusted_extra_deployment_fields_rejected(self):
        self.deployment['admitted'] = True
        with self.assertRaises(ValueError): self.launcher()
        self.assertFalse(domain.CONFIG.exists())
