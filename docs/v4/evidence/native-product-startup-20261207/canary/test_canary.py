"""Prepared NOT_RUN: static policy + mock barrier/read helpers, no domain/CLI."""
import base64
import errno
import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


class NoModelCanaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.controller=load('fixed_native_canary','canary.py');cls.probe=load('fixed_native_canary_probe','canary-probe.py')

    def test_embedded_probe_is_exact_separate_original_bytes(self):
        self.assertEqual(base64.b64decode(self.controller.PROBE_BASE64,validate=True),Path(__file__).with_name('canary-probe.py').read_bytes())

    def test_same_policy_prefix_but_explicit_different_sandbox_entry(self):
        from framework.adapters import native_cgroup
        expected=native_cgroup.fixed_argv(str(self.controller.WORK))
        actual=self.controller.policy_argv()
        self.assertEqual(actual[:actual.index('sandbox')],expected[:expected.index('exec')])
        self.assertEqual(actual[actual.index('sandbox'):],['sandbox','-P','v4native','-C',str(self.controller.WORK),
            '--',self.controller.PYTHON,'-I','-B','-S',str(self.controller.WORK/'probe.py')])
        self.assertNotEqual(self.controller.ROOT,native_cgroup.BASE)

    def test_exact_release_requires_full_frame_and_eof(self):
        m=self.controller
        with patch.object(m.time,'monotonic',return_value=1),patch.object(m.select,'select',return_value=([3],[],[])), \
             patch.object(m.os,'read',side_effect=[m.RELEASE,b'']):self.assertTrue(m.wait_release(3))

    def test_parent_eof_and_extra_release_bytes_never_execute(self):
        m=self.controller
        for values in ([b''],[m.RELEASE+b'x'],[m.RELEASE[:3],b'']):
            with patch.object(m.time,'monotonic',return_value=1),patch.object(m.select,'select',return_value=([3],[],[])), \
                 patch.object(m.os,'read',side_effect=values):self.assertFalse(m.wait_release(3))

    def test_barrier_timeout_never_reads(self):
        m=self.controller
        with patch.object(m.time,'monotonic',return_value=1),patch.object(m.select,'select',return_value=([],[],[])),patch.object(m.os,'read') as read:
            self.assertFalse(m.wait_release(3));read.assert_not_called()

    def test_denied_open_never_writes_parent_or_peer(self):
        m=self.probe
        for code in (errno.EACCES,errno.EPERM,errno.ENOENT,errno.EROFS):
            with patch.object(m.os,'open',side_effect=OSError(code,'synthetic')),patch.object(m.os,'write') as write:
                self.assertTrue(m.denied_open(m.PARENT/'cgroup.procs',m.os.O_WRONLY));write.assert_not_called()
        with patch.object(m.os,'open',return_value=91),patch.object(m.os,'close') as close,patch.object(m.os,'write') as write:
            self.assertFalse(m.denied_open(m.PEER/'cgroup.procs',m.os.O_WRONLY));close.assert_called_once_with(91);write.assert_not_called()

    def test_unrelated_open_error_is_not_isolation_success(self):
        m=self.probe
        with patch.object(m.os,'open',side_effect=OSError(errno.EIO,'synthetic')):
            self.assertFalse(m.denied_open(m.ROOT/'control-marker',m.os.O_RDONLY))

    def test_socket_creation_failure_is_not_connect_denial(self):
        m=self.probe
        with patch.object(m.socket,'socket',side_effect=OSError(errno.EPERM,'synthetic')):
            self.assertFalse(m.dbus_connect_denied())

    def test_dbus_requires_actual_connect_denial_not_success_or_timeout(self):
        from unittest.mock import Mock
        m=self.probe
        for error,expected in ((OSError(errno.EACCES,'synthetic'),True),(TimeoutError(),False),(None,False)):
            sock=Mock();sock.connect.side_effect=error
            with patch.object(m.socket,'socket',return_value=sock):self.assertEqual(m.dbus_connect_denied(),expected)
            sock.connect.assert_called_once_with('/run/user/1000/bus');sock.close.assert_called_once()

    def test_child_regular_output_hard_limit_and_signal_are_fixed(self):
        m=self.controller
        with patch.object(m.resource,'setrlimit') as limit,patch.object(m.signal,'signal') as sig:
            m.limit_child_output()
        limit.assert_called_once_with(m.resource.RLIMIT_FSIZE,(65536,65536))
        sig.assert_called_once_with(m.signal.SIGXFSZ,m.signal.SIG_DFL)

    def test_export_preserves_exact_fixed_raw_bytes_and_missing_records(self):
        import hashlib
        m=self.controller
        def original(path,limit):
            self.assertEqual(limit,65536)
            if path==m.RECORDS/'stderr.log':return b'original\x00stderr\n'
            raise FileNotFoundError()
        with patch.object(m,'read',side_effect=original):value=m.export_evidence()
        self.assertEqual(set(value['files']),{'records/stderr.log'})
        row=value['files']['records/stderr.log']
        self.assertEqual(base64.b64decode(row['base64']),b'original\x00stderr\n')
        self.assertEqual(row['sha256'],hashlib.sha256(b'original\x00stderr\n').hexdigest())
        self.assertEqual(value['errors'],[]);self.assertIn('records/joined.json',value['missing'])

    def test_slow_release_intent_never_releases_after_ordinary_deadline(self):
        m=self.controller;clock={'now':1}
        def slow_note(*_):clock['now']=41
        with patch.object(m,'STOP',False),patch.object(m,'note',side_effect=slow_note), \
             patch.object(m.time,'monotonic',side_effect=lambda:clock['now']),patch.object(m.time,'time',return_value=10), \
             patch.object(m.os,'write') as write:
            with self.assertRaises(ValueError):m.release_child(3,100,1,40,900)
            write.assert_not_called()

    def test_release_refuses_expiry_or_stop_after_intent(self):
        m=self.controller
        for stopped,wall in ((False,900),(True,10)):
            with patch.object(m,'STOP',stopped),patch.object(m,'note') as note, \
                 patch.object(m.time,'monotonic',return_value=2),patch.object(m.time,'time',return_value=wall), \
                 patch.object(m.os,'write') as write:
                with self.assertRaises(ValueError):m.release_child(3,100,1,40,900)
                note.assert_called_once();write.assert_not_called()

    def test_source_reader_rejects_links_and_exclusive_write_retains_original(self):
        m=self.controller
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary).resolve();p=root/'original';m.save(p,b'original')
            with self.assertRaises(FileExistsError):m.save(p,b'new')
            self.assertEqual(p.read_bytes(),b'original');(root/'link').symlink_to(p)
            with self.assertRaises(OSError):m.read(root/'link')

    def test_cli_rejects_missing_or_arbitrary_parameters_before_effects(self):
        m=self.controller
        for argv in (['-'],['-','/other/path','anything'],['-','a'*64,'x','extra']):
            with patch.object(m.sys,'argv',argv),patch.object(m,'save') as write,patch.object(m.os,'fork') as fork:
                with self.assertRaises(ValueError):m.main()
                write.assert_not_called();fork.assert_not_called()
