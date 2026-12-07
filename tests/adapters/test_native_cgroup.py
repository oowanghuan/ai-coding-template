"""Prepared only: fake kernel/clock evidence, no cgroup/provider admission.

No test executes a CLI or mutates a real cgroup. Run only in the separately
reviewed credentialless test domain. A synthetic receipt is not OS evidence.
"""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from framework.adapters import native_cgroup as m


class NativeCgroupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.registration = dict(format='native-cgroup-registration/1', invocation_id='inv-' + 'a' * 64,
            binding_sha256='b' * 64, intent_sha256='c' * 64, review_sha256='d' * 64,
            authority=dict(assignment_id='assignment-1', workspace_id='workspace-1', epoch=1, token=2),
            parent_identity=dict(device=2, inode=3), workspace='/project/.ai-org/workspaces/workspace-1',
            prompt_sha256=m.PROMPT_SHA, expires_at='2026-12-07T23:59:59Z')
        self.pin = m.sha(m.canonical(self.registration))

    def domain(self):
        return m.OwnedCgroup(self.registration, registration_sha256=self.pin, record_root=self.root)

    def receipts(self):
        name = m.validate_registration(self.registration)
        ident = dict(device=2, inode=10)
        join = dict(pid=42, start_ticks=12345, identity=ident)
        values = {
            'domain-intent': dict(format='native-cgroup-intent/1', registration=self.registration,
                                  registration_sha256=self.pin, name=name),
            'domain-created': dict(identity=ident, name=name),
            'limits-intent': {'pids.max': 64, 'memory.max': 2147483648},
            'limits-observed': {'pids.max': '64\n', 'memory.max': '2147483648\n'},
            'fork-intent': dict(argv_sha256=m.sha(m.canonical(m.fixed_argv(self.registration['workspace']))),
                                prompt_sha256=self.registration['prompt_sha256']),
            'join-intent': join,
            'joined': dict(**join, membership='0::' + m.RELATIVE_PARENT + '/' + name + '\n'),
            'release-intent': dict(pid=42, start_ticks=12345),
            'stop-intent': dict(identity=ident, name=name),
            'empty-observed': dict(identity=ident, events='populated 0\nfrozen 0\n', child_pid=42,
                                   child_start_ticks=12345, child_wait_status=9),
            'remove-intent': dict(identity=ident, name=name),
            'removed': dict(identity=ident, name=name, original_domain_empty=True,
                            original_domain_removed=True, writer_stop_confirmed=False,
                            external_effects='unverified', execution_admitted=False),
        }
        for key, value in values.items():
            m.save_new(self.root, key + '.json', value)
        return values

    def rewrite(self, name, value):
        (self.root / (name + '.json')).write_bytes(m.canonical(value))

    def test_registration_exact_original_identity(self):
        self.assertEqual(m.validate_registration(self.registration), 'v4-native-' + 'a' * 64)
        self.assertEqual(self.domain().path.parent, m.PARENT)

    def test_registration_rejects_extra_boolean_epoch_and_wrong_workspace(self):
        for change in ('extra', 'boolean', 'workspace', 'parent'):
            value = copy.deepcopy(self.registration)
            if change == 'extra': value['admitted'] = True
            if change == 'boolean': value['authority']['epoch'] = True
            if change == 'workspace': value['workspace'] = '/project/.ai-org/workspaces/other'
            if change == 'parent': value['parent_identity']['inode'] = True
            with self.subTest(change=change), self.assertRaises(ValueError): m.validate_registration(value)

    def test_registration_pin_mismatch_before_effect(self):
        with patch.object(m.os, 'fork') as fork, self.assertRaises(ValueError):
            m.OwnedCgroup(self.registration, registration_sha256='0' * 64, record_root=self.root)
        fork.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_fixed_argv_no_shell_systemd_or_arbitrary_command(self):
        argv = m.fixed_argv(self.registration['workspace'])
        self.assertEqual(argv[0], m.CODEX)
        self.assertEqual(argv[-3:], ['-C', self.registration['workspace'], '-'])
        self.assertIn('approval_policy="never"', argv)
        self.assertIn('permissions.v4native.network.enabled=false', argv)
        self.assertFalse(any('systemd-run' in x or 'dbus' in x or 'cpu.max' in x for x in argv))

    def test_barrier_exact_release_and_eof(self):
        with patch.object(m.time, 'monotonic', return_value=1), patch.object(m.select, 'select', return_value=([3], [], [])), \
                patch.object(m.os, 'read', side_effect=[m.RELEASE, b'']):
            self.assertTrue(m.wait_release(3))

    def test_barrier_parent_eof_without_release(self):
        with patch.object(m.time, 'monotonic', return_value=1), patch.object(m.select, 'select', return_value=([3], [], [])), \
                patch.object(m.os, 'read', return_value=b''):
            self.assertFalse(m.wait_release(3))

    def test_barrier_extra_bytes_and_partial_eof_refused(self):
        for chunks in ([m.RELEASE + b'x'], [m.RELEASE[:4], b'']):
            with self.subTest(chunks=chunks), patch.object(m.time, 'monotonic', return_value=1), \
                    patch.object(m.select, 'select', return_value=([3], [], [])), patch.object(m.os, 'read', side_effect=chunks):
                self.assertFalse(m.wait_release(3))

    def test_barrier_timeout_does_not_read(self):
        with patch.object(m.time, 'monotonic', return_value=1), patch.object(m.select, 'select', return_value=([], [], [])), \
                patch.object(m.os, 'read') as read:
            self.assertFalse(m.wait_release(3))
        read.assert_not_called()

    def test_fsync_failure_prevents_cgroup_creation(self):
        domain = self.domain()
        with patch.object(domain, '_platform'), patch.object(m.time, 'time', return_value=1), \
                patch.object(m.os, 'fsync', side_effect=OSError('synthetic')), patch.object(Path, 'mkdir') as mkdir:
            with self.assertRaises(OSError): domain.create()
        mkdir.assert_not_called()
        self.assertTrue((self.root / 'domain-intent.json').exists())

    def test_original_intent_cannot_be_replaced(self):
        m.save_new(self.root, 'domain-intent.json', {'unknown': True})
        original = (self.root / 'domain-intent.json').read_bytes()
        with self.assertRaises(FileExistsError): m.save_new(self.root, 'domain-intent.json', {'unknown': False})
        self.assertEqual((self.root / 'domain-intent.json').read_bytes(), original)

    def test_regular_reader_rejects_symlink(self):
        (self.root / 'original').write_bytes(b'{}')
        (self.root / 'link').symlink_to('original')
        with self.assertRaises(OSError): m.read_regular(self.root / 'link')

    def test_events_rejects_duplicate_and_unknown_keys(self):
        for raw in (b'populated 1\npopulated 0\nfrozen 0\n', b'populated 0\n',
                    b'populated 0\nfrozen 0\nother 0\n', b'populated false\nfrozen 0\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): m.events(raw)

    def test_synthetic_receipt_never_becomes_recovery_admission(self):
        self.receipts()
        observed = m.observe_domain(self.root, registration_sha256=self.pin)
        self.assertTrue(observed['original_domain_empty'])
        self.assertTrue(observed['original_domain_removed'])
        self.assertIs(observed['writer_stop_confirmed'], False)
        self.assertIs(observed['execution_admitted'], False)
        self.assertEqual(observed['external_effects'], 'unverified')
        self.assertNotIn('writers', observed)

    def test_missing_stop_or_removal_receipt_refused(self):
        self.receipts()
        (self.root / 'stop-intent.json').unlink()
        with self.assertRaises(FileNotFoundError): m.observe_domain(self.root, registration_sha256=self.pin)

    def test_changed_original_domain_identity_refused(self):
        values = self.receipts()
        changed = copy.deepcopy(values['joined'])
        changed['identity']['inode'] = 99
        self.rewrite('joined', changed)
        with self.assertRaises(ValueError): m.observe_domain(self.root, registration_sha256=self.pin)

    def test_boolean_alias_cannot_mint_stopped_or_admitted(self):
        values = self.receipts()
        changed = copy.deepcopy(values['removed'])
        changed['writer_stop_confirmed'] = 0
        self.rewrite('removed', changed)
        with self.assertRaises(ValueError): m.observe_domain(self.root, registration_sha256=self.pin)

    def test_duplicate_json_field_refused(self):
        self.receipts()
        (self.root / 'release-intent.json').write_bytes(b'{"pid":1,"pid":42,"start_ticks":12345}')
        with self.assertRaises(ValueError): m.observe_domain(self.root, registration_sha256=self.pin)

    def test_populated_or_nonterminal_wait_status_refused(self):
        values = self.receipts()
        for field, value in (('events', 'populated 1\nfrozen 0\n'), ('child_wait_status', 4991)):
            changed = dict(values['empty-observed'], **{field: value})
            self.rewrite('empty-observed', changed)
            with self.subTest(field=field), self.assertRaises(ValueError): m.observe_domain(self.root, registration_sha256=self.pin)

    def test_expired_spawn_never_forks(self):
        domain = self.domain()
        domain._deadline = 2
        with patch.object(domain, '_same'), patch.object(m.time, 'monotonic', return_value=3), \
                patch.object(m.os, 'fork') as fork:
            with self.assertRaises(ValueError): domain.spawn_fixed(prompt_sha256=self.registration['prompt_sha256'])
        fork.assert_not_called()

    def test_arbitrary_pid_cannot_join(self):
        domain = self.domain()
        domain.pid = 42
        with patch.object(domain, '_write') as write:
            with self.assertRaises(ValueError): domain._bind_blocked_child()
        write.assert_not_called()

    def test_release_failure_always_closes_without_sending(self):
        domain = self.domain()
        with patch.object(domain, '_same', side_effect=ValueError('synthetic')), \
                patch.object(m.os, 'write') as write, patch.object(m.os, 'close') as close:
            with self.assertRaises(ValueError): domain.release(8)
        write.assert_not_called()
        close.assert_called_once_with(8)

    def test_monitor_always_stops_original_domain_even_on_wait_error(self):
        domain = self.domain()
        domain.pid = 42
        domain._fork_owned = True
        domain._deadline = 10
        with patch.object(m.time, 'monotonic', return_value=1), patch.object(m.time, 'time', return_value=1), \
                patch.object(m.os, 'waitpid', side_effect=ChildProcessError()), patch.object(domain, 'stop_owned') as stop:
            with self.assertRaises(ChildProcessError): domain.monitor()
        stop.assert_called_once_with()

    def test_standalone_entry_is_disabled_without_exact_fixed_argv(self):
        with patch.object(m, 'read_regular') as read:
            for args in ([], ['other', 'a' * 64], [str(m.WRAPPER)], [str(m.WRAPPER), 'a' * 64, 'extra']):
                with self.subTest(args=args), self.assertRaises(ValueError): m.main(args)
        read.assert_not_called()

    def test_executor_configuration_has_no_invocation_hash_cycle(self):
        config = dict(format='native-cgroup-launch/1', operation_id='original-launch',
            authority=self.registration['authority'], workspace=self.registration['workspace'],
            selection={'adapter_id':'codex','agent_tool':'codex','model':None},
            work_package_id='WP-NATIVE', baseline_sha='1' * 40, wrapper_sha256='2' * 64,
            **{k:self.registration[k] for k in ('prompt_sha256','expires_at','parent_identity','review_sha256')})
        raw = m.canonical(config)
        args = m.executor_configuration(raw)
        self.assertEqual(args['argv'], [m.PYTHON, '-I', '-B', '-S', str(m.WRAPPER), m.sha(raw)])
        self.assertEqual(args['pinned_files'][str(m.CONFIG)], m.sha(raw))
        self.assertNotIn('invocation_id', config)
        self.assertNotIn('binding_sha256', config)

    def test_fixed_prompt_pin_cannot_be_replaced(self):
        value = copy.deepcopy(self.registration)
        value['prompt_sha256'] = '0' * 64
        with self.assertRaises(ValueError): m.validate_registration(value)
