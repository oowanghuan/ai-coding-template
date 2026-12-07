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


class UserServiceCanaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manager=load('fixed_canary_manager','remote-manager.py')
        cls.controller=load('fixed_service_canary','canary.py')

    def test_embedded_controller_exact_source_and_original_failure_pins(self):
        import hashlib,json
        m=self.manager
        self.assertEqual(base64.b64decode(m.CONTROLLER_BASE64),Path(__file__).with_name('canary.py').read_bytes())
        self.assertEqual(m.CONTROLLER_SHA,hashlib.sha256(Path(__file__).with_name('canary.py').read_bytes()).hexdigest())
        original=Path(__file__).with_name('ORIGINAL-FAILED-CLOSURE.json').read_bytes()
        self.assertEqual(m.FAILURE_SHA,hashlib.sha256(original).hexdigest())
        facts=json.loads(original)
        for name,pin in m.OLD_RECEIPTS.items():self.assertEqual(pin,facts['raw_files'][name]['sha256'])
        self.assertEqual(facts['original_state'],'unknown')
        self.assertFalse(facts['barrier_released'])

    def test_fixed_service_has_all_descendants_below_unit_and_no_scope_migration(self):
        m=self.manager;c=self.controller;argv=m.start_argv('a'*64,'e30=')
        self.assertNotIn('--scope',argv)
        self.assertIn('--unit='+m.UNIT,argv)
        self.assertIn('--property=KillMode=control-group',argv)
        self.assertIn('--property=Delegate=memory pids',argv)
        self.assertIn('--property=RuntimeMaxSec=50s',argv)
        self.assertIn('--property=TasksMax=32',argv)
        self.assertIn('--property=MemoryMax=536870912',argv)
        self.assertEqual(c.PARENT,m.GROUP)
        self.assertEqual({c.CHILD.parent,c.PEER.parent,c.SUPERVISOR.parent},{m.GROUP})
        self.assertNotEqual(m.BASE,m.OLD)

    def test_service_trampoline_replaces_environment_and_does_not_receive_manager_bus(self):
        m=self.manager;argv=m.start_argv('a'*64,'e30=')
        text=argv[-1]
        self.assertTrue(text.startswith('import os;os.execve('))
        self.assertIn(repr(m.CLEAN_ENV),text)
        self.assertNotIn('DBUS_SESSION_BUS_ADDRESS',text)
        self.assertNotIn('XDG_RUNTIME_DIR',text)
        self.assertEqual(set(m.CLEAN_ENV),{'HOME','PATH','LANG','TERM'})
        self.assertIn('DBUS_SESSION_BUS_ADDRESS',m.MANAGER_ENV)

    def good_properties(self):
        m=self.manager
        result={k:'' for k in m.PROPERTIES}
        result.update(LoadState='loaded',ActiveState='active',SubState='running',InvocationID='a'*32,
            ControlGroup=m.RELATIVE,MainPID='123',Delegate='yes',DelegateControllers='memory pids',
            KillMode='control-group',LimitFSIZE='1048576',MemoryMax='536870912',TasksMax='32',RuntimeMaxUSec='50s',TimeoutStopUSec='5s',Type='exec')
        return result

    def test_requested_properties_are_not_substitute_for_actual_show(self):
        m=self.manager
        m.expected_active(self.good_properties())
        for key,value in (('Delegate','no'),('DelegateControllers','cpu memory pids'),('KillMode','process'),
                          ('MemoryMax','infinity'),('TasksMax','infinity'),('RuntimeMaxUSec','1min'),
                          ('TimeoutStopUSec','infinity'),('ControlGroup','/elsewhere'),('MainPID','0')):
            with self.subTest(key=key),self.assertRaises(ValueError):m.expected_active(dict(self.good_properties(),**{key:value}))

    def test_unit_properties_reject_duplicate_and_unselected_fields(self):
        m=self.manager
        for raw in (b'LoadState=loaded\nLoadState=not-found\n',b'Environment=secret\n',b'bad-line\n'):
            with self.assertRaises(ValueError):m.parse_properties(raw)

    def test_main_exit_is_not_unit_absence_or_terminal_proof(self):
        m=self.manager
        self.assertFalse(m.unit_missing(dict(LoadState='loaded',ActiveState='inactive',MainPID='0')))
        self.assertFalse(m.unit_missing(dict(LoadState='not-found',ActiveState='inactive',MainPID='0',InvocationID='a'*32)))
        self.assertTrue(m.unit_missing(dict(LoadState='not-found',ActiveState='inactive',MainPID='0',InvocationID='',ControlGroup='')))

    def test_expired_or_stopped_manager_never_starts_ordinary_effect(self):
        m=self.manager
        for stopped,mono,wall in ((True,1,1),(False,40,1),(False,1,900)):
            with patch.object(m,'STOP',stopped),patch.object(m.time,'monotonic',return_value=mono),patch.object(m.time,'time',return_value=wall):
                with self.assertRaises(ValueError):m.ordinary(40,900)

    def test_unit_layout_rejects_other_internal_process_before_any_write(self):
        m=self.controller
        unit={'unit_identity':{'device':1,'inode':2},'main_start_ticks':1,'invocation_id':'a'*32}
        with patch.object(m,'identity',return_value=unit['unit_identity']),patch.object(Path,'lstat'), \
             patch.object(m,'read',return_value=b'999999\n'),patch.object(m,'note') as note, \
             patch.object(Path,'mkdir') as mkdir,patch.object(m.os,'write') as write:
            with self.assertRaises(ValueError):m.prepare_owned_unit(unit,40,900)
            note.assert_not_called();mkdir.assert_not_called();write.assert_not_called()


class ClientOutputBoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manager=load('fixed_service_output_manager','remote-manager.py')

    def test_actual_preexec_hooks_set_distinct_hard_limits_and_default_signal(self):
        m=self.manager
        for hook,size in ((m.limit_service_client,1048576),(m.limit_property_client,65536)):
            with patch.object(m.resource,'setrlimit') as limit,patch.object(m.signal,'signal') as sig:
                hook()
            limit.assert_called_once_with(m.resource.RLIMIT_FSIZE,(size,size))
            sig.assert_called_once_with(m.signal.SIGXFSZ,m.signal.SIG_DFL)

    def capture(self,stdout=b'raw-out',stderr=b'raw-error',timeout=False,popen_error=False,read_failure=False):
        from unittest.mock import Mock
        m=self.manager
        proc=Mock();proc.returncode=0
        proc.poll.return_value=0;proc.wait.return_value=0
        if timeout:
            proc.returncode=-9;proc.poll.return_value=None
            proc.wait.side_effect=[m.subprocess.TimeoutExpired('fixed',3),-9]
        def spawn(*args,**kwargs):
            self.assertIs(kwargs['preexec_fn'],m.limit_property_client)
            self.assertEqual(kwargs['env'],m.MANAGER_ENV)
            self.assertNotIn('capture_output',kwargs)
            if popen_error:raise OSError('synthetic before-spawn failure')
            kwargs['stdout'].write(stdout);kwargs['stderr'].write(stderr)
            return proc
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary).resolve();read=m.read
            def actual_read(path,limit):
                if read_failure and path.name=='00.stdout':raise OSError('synthetic read failure')
                return read(path,limit)
            with patch.object(m,'RECORDS',root),patch.object(m,'STOP',False), \
                 patch.object(m.time,'monotonic',return_value=1),patch.object(m.time,'time',return_value=1), \
                 patch.object(m.subprocess,'Popen',side_effect=spawn),patch.object(m,'read',side_effect=actual_read):
                result,out,err=m.capture_property_command([m.SYSTEMCTL,'--user','--no-pager','show',m.UNIT,
                    '--property='+','.join(m.PROPERTIES)],'00',60,40,900,False)
            raw=(root/'00.stdout').read_bytes(),(root/'00.stderr').read_bytes()
        return result,out,err,raw,proc

    def test_fixed_command_captures_both_original_streams_and_completed_hashes(self):
        import hashlib
        result,out,err,raw,_=self.capture(stdout=b'\x00out',stderr=b'\xfferr')
        self.assertEqual(raw,(b'\x00out',b'\xfferr'));self.assertEqual((out,err),raw)
        self.assertEqual(result['state'],'returned')
        self.assertTrue(result['stdout']['complete']);self.assertTrue(result['stderr']['complete'])
        self.assertEqual(result['stdout']['sha256'],hashlib.sha256(raw[0]).hexdigest())

    def test_at_hard_limit_retains_all_bounded_bytes_but_never_complete(self):
        result,out,err,raw,_=self.capture(stdout=b'x'*65536,stderr=b'original-stderr')
        self.assertEqual(out,b'x'*65536);self.assertEqual(err,b'original-stderr');self.assertEqual(raw,(out,err))
        self.assertEqual(result['state'],'unknown');self.assertTrue(result['stdout']['limit_reached'])
        self.assertFalse(result['stdout']['complete']);self.assertFalse(result['stderr']['complete'])

    def test_timeout_retains_partial_bytes_and_only_kills_original_client(self):
        result,out,err,raw,proc=self.capture(stdout=b'partial',stderr=b'diagnostic',timeout=True)
        self.assertEqual(result['state'],'unknown');self.assertIn('TimeoutExpired',result['errors'])
        self.assertEqual((out,err),raw);self.assertEqual(raw,(b'partial',b'diagnostic'))
        self.assertFalse(result['stdout']['complete']);proc.kill.assert_called_once_with()

    def test_spawn_failure_retains_original_empty_files_and_unknown(self):
        result,out,err,raw,_=self.capture(popen_error=True)
        self.assertEqual(result['state'],'unknown');self.assertEqual(raw,(b'',b''))
        self.assertEqual((out,err),raw);self.assertIsNone(result['exit_code'])
        self.assertFalse(result['stdout']['complete'])

    def test_one_stream_read_failure_does_not_discard_other_original_bytes(self):
        result,out,err,raw,_=self.capture(stdout=b'retained-on-disk',stderr=b'original-diagnostic',read_failure=True)
        self.assertEqual(raw,(b'retained-on-disk',b'original-diagnostic'))
        self.assertEqual(result['state'],'unknown');self.assertIsNone(result['stdout']['sha256'])
        self.assertEqual(err,b'original-diagnostic');self.assertFalse(result['stderr']['complete'])

    def test_unlisted_client_command_is_rejected_before_any_file_or_process(self):
        m=self.manager
        with patch.object(m,'save') as save,patch.object(m.subprocess,'Popen') as popen:
            with self.assertRaises(ValueError):m.capture_property_command(['/bin/false'],'00',60,40,900,False)
            save.assert_not_called();popen.assert_not_called()
