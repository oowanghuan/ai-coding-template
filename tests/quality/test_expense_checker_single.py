"""Prepared NOT_RUN. Owned files/pipes; local fake process, clocks and kernel.

No namespace, signal, child process, provider or candidate artifact executes.
The real capture loop/record persistence is exercised through a fake Popen;
actual parent-death, FD closure and denied access require separate admission.
"""
import copy
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import test_expense_checker_launcher as fixture
from framework.quality import expense_checker as checker
from framework.quality import expense_checker_launcher as launch
from framework.quality import expense_checker_single as product


class SingleLevelCheckerTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.ExpenseCheckerLauncherTests('test_exact_original_eight_inputs_and_fixed_roots')
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.output/'expense-check'/'ordinary_and_negative'
        self.root.mkdir(parents=True,mode=0o700);(self.root/'work').mkdir(mode=0o700)
        (self.root/'input.csv').write_bytes(b'item,amount\nA,1\n')
        self.config=copy.deepcopy(self.f.config);self.config['format']='protected-expense-launch/2'
        self.config['single_sha256']='d'*64
        self.pin=launch.sha(launch.canonical(self.config))
        self.child=dict(pid=4242,start_ticks=123,pid_namespace={'device':5,'inode':999},status_sha256='a'*64,namespace_pid=1)
        self.process=None;self.release=None

    def run_case(self,*,fault=None,cleanup_error=False,overflow=False):
        owner=self;wall=launch.time.time();clock={'mono':100.0,'wall':wall};seen={'overflow':0}
        clock_api=SimpleNamespace(monotonic=lambda:clock['mono'],time=lambda:clock['wall'],
            time_ns=lambda:int(clock['wall']*1e9),sleep=lambda _:clock.__setitem__('mono',clock['mono']+.02))
        class Process:
            def __init__(self,argv,**kwargs):
                owner.assertTrue((owner.root/'intent.json').exists())
                owner.assertIn('--as-pid-1',argv);owner.assertIn('inside-case',argv)
                self.pid=7001;self.returncode=None;self.gate=os.dup(kwargs['pass_fds'][0]);os.set_blocking(self.gate,False)
                self.stdout=self.pipe(b'original stdout\n');self.stderr=self.pipe(b'original stderr\n')
                status=launch.canonical({'child-pid':4242})+b'\n'+launch.canonical({'exit-code':0})+b'\n'
                if fault=='status':status=status.splitlines(keepends=True)[0]
                os.write(kwargs['pass_fds'][1],status);owner.process=self
            @staticmethod
            def pipe(raw):
                r,w=os.pipe();os.write(w,raw);os.close(w);return os.fdopen(r,'rb')
            def poll(self):return self.returncode
            def kill(self):
                if cleanup_error:raise PermissionError('synthetic kill denial')
                self.returncode=-9
            def wait(self,timeout):
                if self.gate is not None:
                    try:owner.release=os.read(self.gate,1024)
                    except BlockingIOError:owner.release=b''
                    os.close(self.gate);self.gate=None
                if cleanup_error:raise OSError('synthetic wait failure')
                self.returncode=0;return 0
        original_save=launch.save
        def save(path,raw):
            original_save(path,raw)
            if path==owner.root/'release-intent.json':
                if fault=='stop':launch.STOP=True
                if fault=='wall':clock['wall']=launch.timestamp(owner.config['expires_at'])
                if fault=='monotonic':clock['mono']=111.0
        os_proxy=SimpleNamespace(**{k:getattr(os,k) for k in dir(os)})
        def read(fd,size):
            if overflow and owner.process is not None and fd==owner.process.stdout.fileno() and seen['overflow']<16:
                seen['overflow']+=1;return b'x'*65536
            return os.read(fd,size)
        os_proxy.read=read
        ns=Mock(return_value=(self.child,os.open(os.devnull,os.O_RDONLY)))
        if fault=='identity':
            os.close(ns.return_value[1]);ns.side_effect=ValueError('synthetic foreign namespace')
        self.signals=Mock()
        absent=Mock(side_effect=[False,False,True,True]) if fault=='still-live' else Mock(return_value=True)
        with patch.object(product,'subprocess',SimpleNamespace(Popen=Process,PIPE=-1,DEVNULL=-3,TimeoutExpired=__import__('subprocess').TimeoutExpired)), \
             patch.object(product,'os',os_proxy),patch.object(product,'time',clock_api), \
             patch.object(product,'signal',SimpleNamespace(SIGKILL=9,pidfd_send_signal=self.signals)), \
             patch.object(launch,'save',side_effect=save),patch.object(launch,'namespace_child',ns), \
             patch.object(launch,'original_absent',absent):
            value=product.capture(self.root,self.config,self.pin,self.f.inputs,190.0,checker,launch)
        self.assertIsNotNone(self.process)
        return value

    def test_single_level_view_excludes_all_authority_and_oracle_inputs(self):
        argv=product.command(self.f.inputs,self.root,17,18,'a'*64,'b'*64,launch.LAUNCHER,self.config['expires_at'])
        ro=[argv[i+1:i+3] for i,v in enumerate(argv) if v=='--ro-bind']
        rw=[argv[i+1:i+3] for i,v in enumerate(argv) if v=='--bind']
        self.assertEqual(rw,[[str(self.root/'work'),'/work']])
        self.assertEqual([p for p in ro if p[1].startswith('/case/')],
            [[str(self.f.inputs/'subject/expense_summary.py'),'/case/expense_summary.py'],[str(self.root/'input.csv'),'/case/input.csv']])
        self.assertFalse(any(dst.startswith(('/input','/output','/home','/sys','/run')) for _,dst in ro+rw))
        self.assertNotIn('/usr/bin/bwrap',[dst for _,dst in ro]);self.assertNotIn('--block-fd',argv)
        self.assertEqual(argv.count('--unshare-user'),1);self.assertIn('--die-with-parent',argv)

    def test_v2_exact_extra_source_pin_and_v1_field_set_are_not_interchangeable(self):
        path=self.f.control/'expense_checker_single.py';path.write_bytes(b'pinned trusted stdlib source, not executed')
        config=copy.deepcopy(self.config);config['single_sha256']=launch.sha(path.read_bytes())
        # The shared capture fixture already has a case under its output. This
        # load-only registration positive requires its own genuinely empty one.
        empty_output=self.f.root/'empty-registration-output';empty_output.mkdir(mode=0o700)
        with patch.object(launch,'SINGLE',path),patch.object(launch,'OUTPUT',empty_output):
            launch.CONFIG.write_bytes(launch.canonical(config));pin=launch.sha(launch.CONFIG.read_bytes())
            observed,_,frozen=launch.load(pin)
            self.assertEqual(observed,config);self.assertEqual(frozen[path],path.read_bytes())
            path.write_bytes(b'changed source')
            with self.assertRaises(ValueError):launch.load(pin)
            config['format']='protected-expense-launch/1';launch.CONFIG.write_bytes(launch.canonical(config))
            with self.assertRaises(ValueError):launch.load(launch.sha(launch.CONFIG.read_bytes()))
        self.assertFalse((self.f.root/'launch-intent.json').exists())

    def test_exact_original_case_gate_identity_and_stopped_raw(self):
        obs,domain,stderr,status=self.run_case()
        self.assertEqual(self.release,launch.RELEASE);self.assertEqual(domain['state'],'stopped_observed')
        self.assertTrue(obs['reaped']);self.assertTrue(obs['eof']);self.assertTrue(domain['namespace_init_absent'])
        self.assertFalse(domain['writer_stop_confirmed']);self.assertEqual(obs['whole_domain_stop'],'not_asserted')
        product.validate_domain(domain,(self.root/'namespace-observed.json').read_bytes(),(self.root/'release-intent.json').read_bytes(),
            {'stdout':(self.root/'stdout').read_bytes(),'stderr':stderr,'status':status},pin=self.pin,
            operation_id=self.config['operation_id']+':'+self.root.name,case_id=self.root.name,
            release_frame=launch.RELEASE,parse=launch.parsed)

    def test_foreign_namespace_never_releases_or_claims_stop(self):
        obs,domain,_,_=self.run_case(fault='identity')
        self.assertEqual(self.release,b'');self.assertEqual(domain['state'],'unknown')
        self.assertFalse(domain['namespace_init_absent']);self.assertIsNotNone(obs['stop_reason'])

    def test_known_live_init_cleanup_signals_original_pidfd_and_keeps_unknown(self):
        obs,domain,_,_=self.run_case(fault='still-live')
        self.signals.assert_called_once()
        self.assertEqual(self.signals.call_args.args[1],9)
        self.assertIs(type(self.signals.call_args.args[0]),int)
        self.assertTrue(domain['namespace_init_absent']);self.assertEqual(domain['state'],'unknown')
        self.assertIsNotNone(obs['stop_reason'])

    def test_stop_during_prelaunch_intent_persistence_never_spawns(self):
        original=launch.save;spawn=Mock(side_effect=AssertionError('must not start'))
        def save(path,raw):
            original(path,raw)
            if path==self.root/'intent.json':launch.STOP=True
        with patch.object(launch,'save',side_effect=save), \
             patch.object(product,'subprocess',SimpleNamespace(Popen=spawn,PIPE=-1,DEVNULL=-3,TimeoutExpired=__import__('subprocess').TimeoutExpired)):
            obs,domain,_,_=product.capture(self.root,self.config,self.pin,self.f.inputs,product.time.monotonic()+90,checker,launch)
        spawn.assert_not_called();self.assertTrue((self.root/'intent.json').exists())
        self.assertFalse(obs['launch_attempted']);self.assertEqual(domain['state'],'unknown')

    def test_missing_status_exit_is_unverifiable_even_after_owned_wait(self):
        obs,domain,_,_=self.run_case(fault='status')
        self.assertTrue(obs['reaped']);self.assertEqual(domain['state'],'unknown')
        self.assertEqual((self.root/'bwrap-status').read_bytes(),launch.canonical({'child-pid':4242})+b'\n')

    def test_stop_after_durable_release_intent_does_not_release(self):
        _,domain,_,_=self.run_case(fault='stop')
        self.assertTrue((self.root/'release-intent.json').exists());self.assertEqual(self.release,b'')
        self.assertFalse(domain['release_attempted']);self.assertEqual(domain['state'],'unknown')

    def test_wall_expiry_after_durable_release_intent_does_not_release(self):
        obs,domain,_,_=self.run_case(fault='wall')
        self.assertEqual(self.release,b'');self.assertTrue(obs['timed_out']);self.assertFalse(domain['release_attempted'])

    def test_monotonic_expiry_after_durable_release_intent_does_not_release(self):
        obs,domain,_,_=self.run_case(fault='monotonic')
        self.assertEqual(self.release,b'');self.assertTrue(obs['timed_out']);self.assertFalse(domain['release_attempted'])

    def test_cleanup_failure_keeps_both_original_streams_and_unknown(self):
        obs,domain,_,_=self.run_case(fault='status',cleanup_error=True)
        self.assertEqual((self.root/'stdout').read_bytes(),b'original stdout\n')
        self.assertEqual((self.root/'stderr').read_bytes(),b'original stderr\n')
        self.assertFalse(obs['reaped']);self.assertTrue(domain['cleanup_errors']);self.assertEqual(domain['state'],'unknown')

    def test_stream_prefix_overflow_has_explicit_observed_size_and_unknown(self):
        obs,domain,_,_=self.run_case(overflow=True)
        self.assertTrue(obs['output_limit_exceeded']);self.assertEqual(domain['state'],'unknown')
        row=domain['streams']['stdout'];self.assertTrue(row['truncated']);self.assertGreater(row['observed_size'],row['size'])
        self.assertEqual(len((self.root/'stdout').read_bytes()),checker.LIMIT)

    def test_original_case_intent_collision_never_spawns_again(self):
        self.run_case()
        spawn=Mock(side_effect=AssertionError('must not start'))
        with patch.object(product,'subprocess',SimpleNamespace(Popen=spawn,PIPE=-1,DEVNULL=-3,TimeoutExpired=__import__('subprocess').TimeoutExpired)), \
             self.assertRaises(FileExistsError):
            product.capture(self.root,self.config,self.pin,self.f.inputs,product.time.monotonic()+90,checker,launch)
        spawn.assert_not_called()

    def test_domain_hash_cannot_transfer_to_a_different_case_or_original_operation(self):
        _,domain,stderr,status=self.run_case()
        for change in ({'case_id':'decimal_precision'},{'operation_id':'another'},{'namespace_init_absent':False},{'writer_stop_confirmed':True}):
            changed=copy.deepcopy(domain);changed.update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):
                product.validate_domain(changed,(self.root/'namespace-observed.json').read_bytes(),(self.root/'release-intent.json').read_bytes(),
                    {'stdout':(self.root/'stdout').read_bytes(),'stderr':stderr,'status':status},pin=self.pin,
                    operation_id=self.config['operation_id']+':'+self.root.name,case_id=self.root.name,release_frame=launch.RELEASE,parse=launch.parsed)

    def test_inside_case_requires_exact_frame_and_eof_then_fixed_exec(self):
        for chunks,good in [([launch.RELEASE,b''],True),([b''],False),([launch.RELEASE[:3],b''],False)]:
            proxy=SimpleNamespace(**{k:getattr(os,k) for k in dir(os)});proxy.getpid=lambda:1;proxy.geteuid=lambda:1000
            parts=iter(chunks);proxy.read=lambda *args:next(parts);proxy.close=lambda _:None
            proxy.execve=Mock(side_effect=RuntimeError('fixed case exec'))
            with patch.object(launch,'os',proxy),patch.object(launch,'sys',SimpleNamespace(platform='linux')), \
                 patch.object(launch,'PYTHON',Path('/usr/bin/python3.14')), \
                 patch.object(launch,'select',SimpleNamespace(select=lambda *args:([17],[],[]))), \
                 patch.object(launch,'read',side_effect=lambda path,*args:b'artifact' if path.name=='expense_summary.py' else b'csv'):
                with self.assertRaises(RuntimeError if good else ValueError):launch.inside_case(17,launch.sha(b'artifact'),launch.sha(b'csv'),self.config['expires_at'])
            self.assertEqual(proxy.execve.call_count,1 if good else 0)
            if good:self.assertEqual(proxy.execve.call_args.args[1],['/usr/bin/python3.14','-I','-B','-S','/case/expense_summary.py','/case/input.csv','--output','/work/output.json'])

    def test_inside_case_slow_input_hash_prevents_exec(self):
        clock=[100.0];parts=iter([launch.RELEASE,b''])
        proxy=SimpleNamespace(**{k:getattr(os,k) for k in dir(os)});proxy.getpid=lambda:1;proxy.geteuid=lambda:1000
        proxy.read=lambda *args:next(parts);proxy.close=lambda _:None;proxy.execve=Mock()
        def read(path,*args):clock[0]=106.0;return b'original'
        with patch.object(launch,'os',proxy),patch.object(launch,'sys',SimpleNamespace(platform='linux')), \
             patch.object(launch,'select',SimpleNamespace(select=lambda *args:([17],[],[]))), \
             patch.object(launch,'time',SimpleNamespace(monotonic=lambda:clock[0],time=lambda:0)),patch.object(launch,'read',side_effect=read), \
             self.assertRaises(ValueError):launch.inside_case(17,launch.sha(b'original'),launch.sha(b'original'),self.config['expires_at'])
        proxy.execve.assert_not_called()
