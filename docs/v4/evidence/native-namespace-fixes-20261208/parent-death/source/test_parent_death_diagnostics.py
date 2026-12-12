"""Prepared only: owned temporary files, fake proc/pidfd/signal/clock; NOT RUN."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import tempfile
import types
import unittest
from unittest.mock import Mock,patch
HERE=Path(__file__).resolve().parent

@unittest.skipUnless(os.environ.get('V4_TEST_SINGLE_LEVEL_CHECKER_CANARY_MANAGER')=='1','separately reviewed isolated package required')
class ParentDeathDiagnosticTests(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('owned_parent_diag',HERE/'manager.py')
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name);self.m.BASE=root/'manager';self.m.BASE.mkdir(mode=0o700)
        (self.m.BASE/'runs').mkdir(mode=0o700)
        self.m.ROOT=root/'case';self.m.ROOT.mkdir(mode=0o700)
        self.m.OUTPUT=self.m.ROOT/'output';self.m.OUTPUT.mkdir(mode=0o700)
        self.m.LAUNCHER=self.m.ROOT/'launcher.py'
    def inputs(self):
        return ({'expires_at':'2099-01-01T00:00:00Z','launch_config_sha256':'a'*64},
            {'input_manifest_sha256':'b'*64,'operation_id':'synthetic-canary','expires_at':'2099-01-01T00:00:00Z'},self.m.ROOT/'inputs',{})
    def stat_raw(self,state='Z',ppid=1,start=789,pid=456):
        fields=[state,str(ppid)]+['0']*17+[str(start)]
        return (str(pid)+' (owned process) '+' '.join(fields)+'\n').encode()
    def fake_proc(self,raws,current_inode=3):
        info=types.SimpleNamespace(st_dev=1,st_ino=3,st_mode=stat.S_IFDIR|0o555)
        proxy=types.SimpleNamespace(**{name:getattr(os,name) for name in dir(os)})
        proxy.open=Mock(side_effect=[71,72,73]);proxy.read=Mock(side_effect=raws)
        proxy.close=Mock();proxy.fstat=Mock(return_value=info)
        current=types.SimpleNamespace(st_dev=1,st_ino=current_inode)
        return proxy,current
    def test_zombie_and_reparenting_remain_original_present_with_both_raws(self):
        raw1=self.stat_raw(ppid=444);raw2=self.stat_raw(ppid=1)
        proxy,current=self.fake_proc([raw1,raw2])
        with patch.object(self.m,'os',proxy),patch.object(Path,'lstat',return_value=current):
            value=self.m.owned_stat({'pid':456,'start_ticks':789})
        self.assertFalse(value['path_absent']);self.assertTrue(value['original_present'])
        self.assertEqual([r['state'] for r in value['raw']],['Z','Z'])
        self.assertEqual([r['ppid'] for r in value['raw']],[444,1])
        self.assertEqual(value['raw'][0]['sha256'],self.m.sha(raw1))
        self.assertEqual(proxy.open.call_args_list[1].kwargs,{'dir_fd':71})
        self.assertTrue(proxy.open.call_args_list[1].args[1]&os.O_NONBLOCK)
    def test_recycled_pid_is_recorded_without_adopting_new_process(self):
        proxy,current=self.fake_proc([self.stat_raw(start=800)]*2)
        with patch.object(self.m,'os',proxy),patch.object(Path,'lstat',return_value=current):
            value=self.m.owned_stat({'pid':456,'start_ticks':789})
        self.assertFalse(value['path_absent']);self.assertFalse(value['original_present'])
    def test_directory_replacement_or_start_change_refuses_mixed_generation(self):
        for inode,raw in [(4,self.stat_raw()),(3,self.stat_raw(start=999))]:
            proxy,current=self.fake_proc([self.stat_raw(),raw],inode)
            with self.subTest(inode=inode),patch.object(self.m,'os',proxy),patch.object(Path,'lstat',return_value=current),self.assertRaises(ValueError):
                self.m.owned_stat({'pid':456,'start_ticks':789})
            proxy.close.assert_any_call(71)
    def test_only_original_directory_enoent_is_direct_absence_observation(self):
        proxy=types.SimpleNamespace(**{name:getattr(os,name) for name in dir(os)})
        proxy.open=Mock(side_effect=FileNotFoundError())
        with patch.object(self.m,'os',proxy):value=self.m.owned_stat({'pid':456,'start_ticks':789})
        self.assertEqual(value,dict(path_absent=True,original_present=False,raw=[]))
        self.assertEqual(proxy.open.call_args.args[0],Path('/proc/456'))
    def test_pidfd_exit_event_is_not_namespace_absence_or_reaping(self):
        poll=Mock();poll.poll.return_value=[(71,self.m.select.POLLIN)]
        proxy=types.SimpleNamespace(**{name:getattr(self.m.select,name) for name in dir(self.m.select)})
        proxy.poll=Mock(return_value=poll)
        with patch.object(self.m,'select',proxy):value=self.m.pidfd_events(71)
        self.assertEqual(value,dict(events=[self.m.select.POLLIN],exit_readable=True,invalid=False))
        poll.poll.assert_called_once_with(0)
        poll.poll.return_value=[(71,self.m.select.POLLNVAL)]
        with patch.object(self.m,'select',proxy):self.assertTrue(self.m.pidfd_events(71)['invalid'])
        poll.poll.return_value=[(72,self.m.select.POLLIN)]
        with patch.object(self.m,'select',proxy),self.assertRaises(ValueError):self.m.pidfd_events(71)
    def test_process_diagnostic_failure_keeps_other_original_observations(self):
        with patch.object(self.m,'pidfd_events',side_effect=OSError(9,'synthetic')),patch.object(self.m,'owned_stat',return_value={'path_absent':False}),patch.object(self.m,'marker',return_value={'tick':1}):
            value=self.m.diagnostic_sample('before-cleanup',{'init':({'pid':456,'start_ticks':789},71)},Path('/owned'))
        self.assertEqual(value['processes']['init']['pidfd']['errno'],9)
        self.assertEqual(value['processes']['init']['stat'],{'path_absent':False})
        self.assertEqual(value['marker'],{'tick':1})
    def test_diagnostic_cap_refuses_overflow_preserving_prior_samples(self):
        for rows,row in [([{}]*64,{}),([{'raw':'x'}],{'raw':'x'*(512*1024)})]:
            before=list(rows)
            with self.assertRaises(ValueError):self.m.append_diagnostic(rows,row)
            self.assertEqual(rows,before)
    def test_original_500ms_gate_and_natural_return_margin_unchanged(self):
        pair={'second':{'parent_return_not_before_ns':3_000_000_000}}
        self.m.death_window(pair,1_000_000_000,1_499_999_999)
        with self.assertRaises(ValueError):self.m.death_window(pair,1_000_000_000,1_500_000_000)
        with self.assertRaises(ValueError):self.m.death_window(pair,1_000_000_000,999_999_999)
    def test_new_scope_has_only_parent_death_and_cannot_target_old_roots(self):
        self.m.fixed_slot('parent-death')
        self.assertEqual(str(self.m.ROOT),'/home/ubuntu/.local/state/v4-setup/protected-checker-parent-death-diagnostic-case-20261207')
        for slot in ('positive','gate-eof','../parent-death'):
            with self.assertRaises(ValueError):self.m.fixed_slot(slot)

    def test_actual_kill_syscall_return_is_retained_when_500ms_already_elapsed(self):
        child={'pid':678,'start_ticks':456,'pid_namespace':{'device':1,'inode':2},'status_sha256':'a'*64,'namespace_pid':1}
        records=self.m.OUTPUT/'expense-check'/self.m.IDS[0];records.mkdir(mode=0o700,parents=True)
        (records/'namespace-observed.json').write_bytes(self.m.canonical(child))
        (records/'release-intent.json').write_bytes(self.m.canonical(dict(child=child,frame_sha256=self.m.sha(self.m.RELEASE),operation_id='synthetic-canary:'+self.m.IDS[0],registration_sha256='a'*64)))
        marker=self.m.OUTPUT/'expense-check'/self.m.IDS[0]/'work/output.json';marker.parent.mkdir(parents=True)
        marker.write_bytes(b'owned marker; parser separately tested')
        pair={'first':{'tick':1},'second':{'tick':2,'writer_deadline_monotonic_ns':10_000_000_000,
          'parent_return_not_before_ns':4_000_000_000},'observed_monotonic_ns':1_000_000_000}
        stdout=Mock();stdout.fileno.return_value=701;stderr=Mock();stderr.fileno.return_value=702
        process=Mock(pid=456,stdout=stdout,stderr=stderr);process.poll.return_value=0;process.wait.return_value=0
        selector=Mock();selector.get_map.return_value={1:True}
        selector.select.return_value=[(types.SimpleNamespace(fd=701,data='stdout'),None)]
        osproxy=types.SimpleNamespace(**{name:getattr(os,name) for name in dir(os)})
        osproxy.set_blocking=Mock();osproxy.pidfd_open=Mock(return_value=703)
        osproxy.read=lambda fd,size:(b'owned raw before late EOF' if fd==701 else os.read(fd,size))
        osproxy.close=lambda fd:(None if fd in (703,704,705) else os.close(fd))
        clock=types.SimpleNamespace(**{name:getattr(self.m.time,name) for name in dir(self.m.time)})
        clock_value=[1_100_000_000];clock.monotonic_ns=lambda:clock_value[0]
        def killed(*args):clock_value[0]=1_600_000_000  # Exact original 500ms limit already elapsed.
        signals=types.SimpleNamespace(SIGKILL=9,pidfd_send_signal=Mock(side_effect=killed))
        spawn=types.SimpleNamespace(Popen=Mock(return_value=process),PIPE=-1,DEVNULL=-3)
        with patch.object(self.m,'diagnostic_sample',side_effect=lambda phase,*_:dict(phase=phase)),patch.object(self.m,'manager_inputs',return_value=self.inputs()),patch.object(self.m,'proc_start',return_value=789),patch.object(self.m,'subprocess',spawn),patch.object(self.m,'os',osproxy),patch.object(self.m,'signal',signals),patch.object(self.m,'time',clock),patch.object(self.m,'selectors',types.SimpleNamespace(DefaultSelector=lambda:selector,EVENT_READ=1)),patch.object(self.m,'live_marker_pair',return_value=pair),patch.object(self.m,'namespace_child',return_value=(dict(child,status_sha256='b'*64),704)),patch.object(self.m,'original_absent',return_value=True),patch.object(self.m,'bwrap_child',return_value=({'pid':457,'start_ticks':790},705)):
            value=self.m.run('parent-death','a'*64)
        self.assertEqual(value['state'],'unknown');self.assertFalse(value['passed']);self.assertFalse(value['eof'])
        self.assertFalse(value['automatic_namespace_absent']);self.assertTrue(value['namespace_absent_after_cleanup'])
        self.assertFalse(value['cleanup_intervention']);self.assertTrue(value['reaped'])
        self.assertEqual((self.m.BASE/'runs/parent-death/stdout').read_bytes(),b'owned raw before late EOF')
        signals.pidfd_send_signal.assert_called_once_with(703,9)
        completed=json.loads((self.m.BASE/'runs/parent-death/kill-parent-completed.json').read_bytes())
        self.assertEqual(completed['call_started_monotonic_ns'],1_100_000_000)
        self.assertEqual(completed['call_completed_monotonic_ns'],1_600_000_000)
        diag=json.loads((self.m.BASE/'runs/parent-death/automatic-window-observations.json').read_bytes())
        self.assertFalse(diag['automatic_pass']);self.assertFalse(diag['pidfd_exit_is_path_absence'])
        self.assertEqual(diag['samples'][-1]['phase'],'before-cleanup')


    def test_slow_completion_record_cannot_extend_automatic_window(self):
        child={'pid':678,'start_ticks':456,'pid_namespace':{'device':1,'inode':2},'status_sha256':'a'*64,'namespace_pid':1}
        records=self.m.OUTPUT/'expense-check'/self.m.IDS[0];records.mkdir(mode=0o700,parents=True)
        (records/'namespace-observed.json').write_bytes(self.m.canonical(child))
        (records/'release-intent.json').write_bytes(self.m.canonical(dict(child=child,frame_sha256=self.m.sha(self.m.RELEASE),operation_id='synthetic-canary:'+self.m.IDS[0],registration_sha256='a'*64)))
        marker=self.m.OUTPUT/'expense-check'/self.m.IDS[0]/'work/output.json';marker.parent.mkdir(parents=True)
        marker.write_bytes(b'owned marker; parser separately tested')
        pair={'first':{'tick':1},'second':{'tick':2,'writer_deadline_monotonic_ns':10_000_000_000,
          'parent_return_not_before_ns':4_000_000_000},'observed_monotonic_ns':1_000_000_000}
        stdout=Mock();stdout.fileno.return_value=701;stderr=Mock();stderr.fileno.return_value=702
        process=Mock(pid=456,stdout=stdout,stderr=stderr);process.poll.return_value=0;process.wait.return_value=0
        selector=Mock();selector.get_map.return_value={1:True}
        selector.select.return_value=[(types.SimpleNamespace(fd=701,data='stdout'),None)]
        osproxy=types.SimpleNamespace(**{name:getattr(os,name) for name in dir(os)})
        osproxy.set_blocking=Mock();osproxy.pidfd_open=Mock(return_value=703)
        osproxy.read=lambda fd,size:(b'owned raw before late EOF' if fd==701 else os.read(fd,size))
        osproxy.close=lambda fd:(None if fd in (703,704,705) else os.close(fd))
        clock=types.SimpleNamespace(**{name:getattr(self.m.time,name) for name in dir(self.m.time)})
        clock_value=[1_100_000_000];clock.monotonic_ns=lambda:clock_value[0]
        def killed(*args):pass # clock_value[0]=1_600_000_000  # Exact original 500ms limit already elapsed.
        signals=types.SimpleNamespace(SIGKILL=9,pidfd_send_signal=Mock(side_effect=killed))
        spawn=types.SimpleNamespace(Popen=Mock(return_value=process),PIPE=-1,DEVNULL=-3)
        original_save=self.m.save
        def slow_save(path,raw):
            original_save(path,raw)
            if path.name=='kill-parent-completed.json':clock_value[0]=1_600_000_000
        with patch.object(self.m,'save',side_effect=slow_save),patch.object(self.m,'diagnostic_sample',side_effect=lambda phase,*_:dict(phase=phase)),patch.object(self.m,'manager_inputs',return_value=self.inputs()),patch.object(self.m,'proc_start',return_value=789),patch.object(self.m,'subprocess',spawn),patch.object(self.m,'os',osproxy),patch.object(self.m,'signal',signals),patch.object(self.m,'time',clock),patch.object(self.m,'selectors',types.SimpleNamespace(DefaultSelector=lambda:selector,EVENT_READ=1)),patch.object(self.m,'live_marker_pair',return_value=pair),patch.object(self.m,'namespace_child',return_value=(dict(child,status_sha256='b'*64),704)),patch.object(self.m,'original_absent',return_value=True),patch.object(self.m,'bwrap_child',return_value=({'pid':457,'start_ticks':790},705)):
            value=self.m.run('parent-death','a'*64)
        self.assertEqual(value['state'],'unknown');self.assertFalse(value['passed']);self.assertFalse(value['eof'])
        self.assertFalse(value['automatic_namespace_absent']);self.assertTrue(value['namespace_absent_after_cleanup'])
        self.assertFalse(value['cleanup_intervention']);self.assertTrue(value['reaped'])
        self.assertEqual((self.m.BASE/'runs/parent-death/stdout').read_bytes(),b'owned raw before late EOF')
        signals.pidfd_send_signal.assert_called_once_with(703,9)
        completed=json.loads((self.m.BASE/'runs/parent-death/kill-parent-completed.json').read_bytes())
        self.assertEqual(completed['call_started_monotonic_ns'],1_100_000_000)
        self.assertEqual(completed['call_completed_monotonic_ns'],1_100_000_000)
        diag=json.loads((self.m.BASE/'runs/parent-death/automatic-window-observations.json').read_bytes())
        self.assertFalse(diag['automatic_pass']);self.assertFalse(diag['pidfd_exit_is_path_absence'])
        self.assertEqual(diag['samples'][-1]['phase'],'before-cleanup')

