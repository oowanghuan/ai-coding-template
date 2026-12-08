"""Prepared NOT_RUN: guardian OS/process/time are explicit fakes.

No fork, Popen, pidfd signal, real case, network or candidate artifact executes.
Owned filesystem fixtures are used only in separately admitted isolated tests.
"""
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from framework.quality import expense_checker_single as product


def encoded(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def digest(raw):return hashlib.sha256(raw).hexdigest()
PARENT=dict(pid=100,start_ticks=12,pid_namespace={'device':5,'inode':99})
GUARD=dict(pid=200,start_ticks=13,pid_namespace={'device':5,'inode':99})
CHILD=dict(pid=300,start_ticks=14,pid_namespace={'device':5,'inode':100},namespace_pid=1,status_sha256='a'*64)
PIN='b'*64
EXPIRY='2026-12-08T06:00:00Z'


def records(*,child=None,pin=PIN,operation_id='op:case',case_id='case'):
    actual_child=copy.deepcopy(CHILD if child is None else child)
    intent=dict(format='expense-guardian-intent/1',registration_sha256=pin,operation_id=operation_id,case_id=case_id,
        parent=copy.deepcopy(PARENT),child=actual_child,deadline_monotonic_ns=110000000000,created_monotonic_ns=100000000000,
        expires_at=EXPIRY,conditional_stop=['parent_exit','deadline','guardian_error'],signal='SIGKILL',target='original_init_pidfd')
    out={'guardian-intent.json':encoded(intent)}
    out['guardian-fork.json']=encoded(dict(format='expense-guardian-fork/1',pid=GUARD['pid'],parent=copy.deepcopy(PARENT),intent_sha256=digest(out['guardian-intent.json'])))
    ready=dict(format='expense-guardian-ready/1',intent_sha256=digest(out['guardian-intent.json']),guardian=copy.deepcopy(GUARD))
    out['guardian-ready.json']=encoded(ready)
    observed=dict(format='expense-guardian-observed/1',guardian=copy.deepcopy(GUARD),parent=copy.deepcopy(PARENT),child=actual_child,
        intent_sha256=digest(out['guardian-intent.json']),ready_sha256=digest(out['guardian-ready.json']))
    out['guardian-observed.json']=encoded(observed)
    result=dict(format='expense-guardian-result/1',intent_sha256=digest(out['guardian-intent.json']),
        ready_sha256=digest(out['guardian-ready.json']),reason='init_exit',signal_attempted=False,signal_returned=False,
        signal_started_monotonic_ns=None,init_pidfd_exit_observed=True,failure=None,exit_code=0,finished_monotonic_ns=105000000000)
    out['guardian-result.json']=encoded(result)
    binding=dict(files_sha256={n:digest(raw) for n,raw in out.items()},guardian=copy.deepcopy(GUARD),reaped=True,exit_code=0)
    return binding,out


class GuardianRecordTests(unittest.TestCase):
    def validate(self,binding,raw,**change):
        args=dict(pin=PIN,operation_id='op:case',case_id='case',expires_at=EXPIRY,parse=json.loads);args.update(change)
        return product.validate_guardian(binding,raw,CHILD,**args)

    def test_complete_normal_receipt_bound_to_original(self):
        binding,raw=records();self.assertEqual(self.validate(binding,raw),binding)

    def test_hash_missing_extra_and_changed_original_reject(self):
        for mode in ('missing','extra','hash','case','expiry'):
            binding,raw=records()
            if mode=='missing':del raw['guardian-ready.json']
            if mode=='extra':raw['invented.json']=b'{}'
            if mode=='hash':raw['guardian-ready.json']+=b' '
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                self.validate(binding,raw,**({'case_id':'other'} if mode=='case' else {'expires_at':'2026-12-09T06:00:00Z'} if mode=='expiry' else {}))

    def test_emergency_signal_never_becomes_completed_result(self):
        for delta in ({'reason':'parent_exit'},{'signal_attempted':True},{'signal_returned':True},
                      {'failure':'OSError'},{'init_pidfd_exit_observed':False},{'exit_code':2}):
            binding,raw=records();value=json.loads(raw['guardian-result.json']);value.update(delta)
            raw['guardian-result.json']=encoded(value);binding['files_sha256']['guardian-result.json']=digest(raw['guardian-result.json'])
            with self.subTest(delta=delta),self.assertRaises(ValueError):self.validate(binding,raw)

    def test_valid_hash_boolean_substitution_cannot_change_original_identity(self):
        binding,raw=records()
        intent=json.loads(raw['guardian-intent.json']);intent['child']['namespace_pid']=True
        raw['guardian-intent.json']=encoded(intent)
        for name in ('guardian-fork.json','guardian-ready.json','guardian-observed.json','guardian-result.json'):
            value=json.loads(raw[name]);value['intent_sha256']=digest(raw['guardian-intent.json'])
            if name=='guardian-observed.json':value['child']=copy.deepcopy(intent['child'])
            if 'ready_sha256' in value:value['ready_sha256']=digest(raw['guardian-ready.json'])
            raw[name]=encoded(value)
        binding['files_sha256']={name:digest(value) for name,value in raw.items()}
        with self.assertRaises(ValueError):self.validate(binding,raw)

    def test_guardian_generation_and_namespace_mismatch_reject(self):
        for delta in ({'pid':300},{'start_ticks':999},{'pid_namespace':CHILD['pid_namespace']}):
            binding,raw=records();binding['guardian'].update(delta)
            with self.subTest(delta=delta),self.assertRaises(ValueError):self.validate(binding,raw)

    def test_unreaped_unknown_and_renewed_deadline_reject(self):
        for mode in ('reaped','exit','late'):
            binding,raw=records()
            if mode=='reaped':binding['reaped']=False
            elif mode=='exit':binding['exit_code']=True
            else:
                value=json.loads(raw['guardian-result.json']);value['finished_monotonic_ns']=114000000000
                raw['guardian-result.json']=encoded(value);binding['files_sha256']['guardian-result.json']=digest(raw['guardian-result.json'])
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.validate(binding,raw)

    def test_v2_domain_cannot_be_consumed_as_v3(self):
        with self.assertRaises(ValueError):
            product.validate_domain({'format':'expense-case-domain/2'},b'{}',b'{}',{},pin=PIN,
                operation_id='op:case',case_id='case',release_frame=b'x',parse=json.loads,expected_version='3',guardian_records={})

    def test_no_subject_done_message_can_disable_protection(self):
        self.assertIsNone(product._guardian_decision(False,False,False,False))
        self.assertEqual(product._guardian_decision(True,False,False,False),'parent_exit')
        self.assertEqual(product._guardian_decision(False,True,False,False),'init_exit')
        self.assertEqual(product._guardian_decision(False,False,True,False),'deadline')
        self.assertEqual(product._guardian_decision(False,False,False,True),'deadline')


class GuardianChildTests(unittest.TestCase):
    def child(self,mode):
        _,raw=records();intent=json.loads(raw['guardian-intent.json']);events=[];killed=[False];polls=[0]
        launch=SimpleNamespace(canonical=encoded,sha=digest,timestamp=lambda _:200.0)
        fake_os=SimpleNamespace(getpid=lambda:200,write=lambda fd,data:(events.append(('ack',data)) or len(data)),
            close=lambda fd:events.append(('close',fd)),_exit=Mock(side_effect=SystemExit))
        fake_clock=SimpleNamespace(monotonic=lambda:111.0 if mode=='deadline' and any(x[0]=='ack' for x in events) else 100.0,
            monotonic_ns=lambda:100000000000,time=lambda:201.0 if mode=='wall' and any(x[0]=='ack' for x in events) else 100.0)
        class Poll:
            def register(self,*args):pass
            def poll(self,*args):polls[0]+=1;return []
        calls={10:0,11:0}
        def exited(fd):
            calls[fd]+=1
            if fd==11:return killed[0] or (mode in ('normal','result-save') and calls[fd]>=2)
            return (mode=='before-ready' or (mode=='parent' and calls[fd]>=2))
        def signal(fd,sig):
            self.assertEqual((fd,sig),(11,9));events.append(('kill',fd));killed[0]=True
        def save(fd,name,data):
            events.append(('save',name))
            if mode=='ready-save' and name=='guardian-ready.json':raise OSError('synthetic fsync')
            if name=='guardian-result.json':
                self.result=json.loads(data)
                if mode=='result-save':raise OSError('synthetic final fsync failure')
        with patch.object(product,'os',fake_os),patch.object(product,'time',fake_clock), \
             patch.object(product,'select',SimpleNamespace(poll=Poll,POLLIN=1)), \
             patch.object(product,'signal',SimpleNamespace(SIGKILL=9,pidfd_send_signal=signal)), \
             patch.object(product,'_pidfd_exited',side_effect=exited),patch.object(product,'_close_except') as closed, \
             patch.object(product,'_proc_identity',return_value=copy.deepcopy(GUARD)), \
             patch.object(product,'_guardian_save',side_effect=save),self.assertRaises(SystemExit):
            product._guardian_child(10,11,12,13,intent,launch)
        closed.assert_called_once_with((10,11,12,13));self.exit=fake_os._exit.call_args.args[0]
        return events

    def test_parent_death_signals_original_init_before_result_io(self):
        events=self.child('parent');kill=events.index(('kill',11));saved=events.index(('save','guardian-result.json'))
        self.assertLess(kill,saved);self.assertEqual(self.result['reason'],'parent_exit');self.assertEqual(self.exit,2)
        self.assertTrue(self.result['signal_attempted']);self.assertTrue(self.result['init_pidfd_exit_observed'])

    def test_normal_init_exit_does_not_signal_and_returns_success(self):
        events=self.child('normal');self.assertFalse(any(e[0]=='kill' for e in events));self.assertEqual(self.exit,0)
        self.assertEqual(self.result['reason'],'init_exit')

    def test_parent_death_during_ready_save_never_acknowledges(self):
        events=self.child('before-ready');self.assertFalse(any(e[0]=='ack' for e in events))
        self.assertIn(('kill',11),events);self.assertEqual(self.exit,2)

    def test_ready_persistence_failure_stops_init_without_waiting_for_result_io(self):
        events=self.child('ready-save');self.assertFalse(any(e[0]=='ack' for e in events))
        self.assertLess(events.index(('kill',11)),events.index(('save','guardian-result.json')))

    def test_monotonic_deadline_signals_original_init(self):
        events=self.child('deadline');self.assertEqual(self.result['reason'],'deadline')
        self.assertIn(('kill',11),events);self.assertEqual(self.exit,2)

    def test_wall_deadline_signals_original_init(self):
        events=self.child('wall');self.assertEqual(self.result['reason'],'deadline')
        self.assertIn(('kill',11),events);self.assertEqual(self.exit,2)

    def test_failed_result_fsync_has_failure_exit_even_if_memory_says_zero(self):
        self.child('result-save');self.assertEqual(self.result['exit_code'],0);self.assertEqual(self.exit,2)

    def test_fd_allowlist_closes_standard_streams_gate_and_all_gaps(self):
        close=Mock()
        with patch.object(product,'os',SimpleNamespace(closerange=close)), \
             patch.object(product,'resource',SimpleNamespace(RLIMIT_NOFILE=7,getrlimit=lambda _:(128,128))):
            product._close_except((10,12,15,16))
        self.assertEqual([x.args for x in close.call_args_list],[(0,10),(11,12),(13,15),(16,16),(17,128)])

    def test_duplicate_or_unbounded_fd_table_rejects(self):
        with self.assertRaises(ValueError):product._close_except((10,10))
        with patch.object(product,'resource',SimpleNamespace(RLIMIT_NOFILE=7,getrlimit=lambda _:(128,-1))),self.assertRaises(ValueError):
            product._close_except((10,11))


class GuardianStartTests(unittest.TestCase):
    def start(self,mode):
        files={};closed=[];killed=[];fork=Mock(return_value=200);ack=[product.GUARD_READY,b'']
        if mode=='bad-ack':ack=[b'BAD',b'']
        launch=SimpleNamespace(STOP=False,canonical=encoded,sha=digest,parsed=json.loads,timestamp=lambda _:200.0,
            save=lambda path,data:files.__setitem__(path.name,data),read=lambda path,*args:files[path.name])
        _,normal=records();files['guardian-ready.json']=normal['guardian-ready.json']
        fake_os=SimpleNamespace(getpid=lambda:100,pidfd_open=lambda pid:pid+1000,
            open=lambda *args:12,O_RDONLY=0,O_DIRECTORY=1,O_NOFOLLOW=2,O_CLOEXEC=4,
            pipe2=lambda _:(13,14),listdir=lambda _:['100'],fork=fork,close=closed.append,set_blocking=lambda *args:None,
            read=lambda *args:ack.pop(0),WNOHANG=1,waitpid=lambda *args:(200,0))
        if mode=='fork-error':fork.side_effect=OSError('synthetic fork')
        clock=SimpleNamespace(monotonic=lambda:100.0,monotonic_ns=lambda:100000000000,time=lambda:100.0,sleep=lambda _:None)
        domain=dict(registration_sha256=PIN,operation_id='op:case',case_id='case')
        def identity(pid):return copy.deepcopy(PARENT if pid==100 else GUARD)
        with patch.object(product,'os',fake_os),patch.object(product,'time',clock), \
             patch.object(product,'select',SimpleNamespace(select=lambda *args:([13],[],[]))), \
             patch.object(product,'signal',SimpleNamespace(SIGKILL=9,pidfd_send_signal=lambda fd,sig:killed.append((fd,sig)))), \
             patch.object(product,'_pidfd_exited',return_value=mode=='guardian-dead'), \
             patch.object(product,'_proc_identity',side_effect=identity):
            if mode=='normal':
                handle=product._guardian_start(Path('/fixed/case'),CHILD,11,domain,110.0,EXPIRY,launch)
                self.assertEqual(handle['pidfd'],1200);self.assertFalse(handle['reaped'])
            else:
                with self.assertRaises((ValueError,OSError)):
                    product._guardian_start(Path('/fixed/case'),CHILD,11,domain,110.0,EXPIRY,launch)
        return files,killed,fork

    def test_original_intent_and_spawn_identity_precede_handshake(self):
        files,killed,fork=self.start('normal');self.assertIn('guardian-intent.json',files)
        self.assertIn('guardian-observed.json',files);self.assertFalse(killed);fork.assert_called_once()

    def test_wrong_handshake_stops_original_init_and_preserves_identity(self):
        files,killed,_=self.start('bad-ack');self.assertEqual(killed,[(11,9)])
        self.assertIn('guardian-observed.json',files)

    def test_fork_failure_does_not_make_second_guardian(self):
        files,killed,fork=self.start('fork-error');self.assertEqual(killed,[(11,9)]);fork.assert_called_once()
        self.assertIn('guardian-intent.json',files)

    def test_dead_guardian_never_returns_release_handle(self):
        files,killed,_=self.start('guardian-dead');self.assertEqual(killed,[(11,9)])
        self.assertIn('guardian-observed.json',files)


class GuardianCaptureTests(unittest.TestCase):
    def setUp(self):
        import test_expense_checker_single as fixture
        self.f=fixture.SingleLevelCheckerTests('test_exact_original_case_gate_identity_and_stopped_raw')
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.f.config['format']='protected-expense-launch/3'
        self.f.pin=digest(encoded(self.f.config));self.handle=None

    def capture(self,mode):
        import os
        def start(root,child,initfd,domain,end,expiry,launch):
            self.assertFalse((root/'release-intent.json').exists())
            if mode=='not-ready':raise ValueError('synthetic absent guardian readiness')
            if mode=='stop-after-ready':launch.STOP=True
            launch.save(root/'guardian-ready.json',b'fixed ready bytes')
            launch.save(root/'guardian-observed.json',b'fixed original guardian bytes')
            self.handle=dict(pid=999,pidfd=os.open(os.devnull,os.O_RDONLY),identity=copy.deepcopy(GUARD),
                reaped=True,exit_code=0,setup={'setup_errors':[]})
            return self.handle
        checks=[0]
        def exited(fd):
            checks[0]+=1
            if mode=='dies-after-release':
                if self.handle and fd==self.handle['pidfd'] and checks[0]>=2:return True
                return False
            return False
        def finish(handle,root,end,launch):
            self.assertIs(handle,self.handle)
            self.assertEqual(self.f.release,launch.RELEASE)
            if mode=='result-unknown':raise ValueError('guardian actual wait status failed')
            return {'synthetic_complete_binding':True}
        with patch.object(product,'_guardian_start',side_effect=start), \
             patch.object(product,'_guardian_finish',side_effect=finish) as complete, \
             patch.object(product,'_pidfd_exited',side_effect=exited):
            value=self.f.run_case(fault='still-live' if mode=='dies-after-release' else None)
        return value,complete

    def test_complete_capture_requires_guardian_then_original_eof_reap_and_absence(self):
        (obs,domain,_,_),complete=self.capture('normal')
        self.assertEqual(domain['format'],'expense-case-domain/3');self.assertEqual(domain['state'],'stopped_observed')
        self.assertTrue(obs['eof']);self.assertTrue(obs['reaped']);self.assertTrue(domain['namespace_init_absent'])
        self.assertFalse(domain['writer_stop_confirmed']);complete.assert_called_once()
        release=json.loads((self.f.root/'release-intent.json').read_bytes())
        self.assertEqual(release['guardian_ready_sha256'],digest(b'fixed ready bytes'))

    def test_missing_readiness_or_stop_before_release_never_sends_frame(self):
        (obs,domain,_,_),complete=self.capture('not-ready')
        self.assertEqual(self.f.release,b'');self.assertFalse(domain['release_attempted'])
        self.assertEqual(domain['state'],'unknown');complete.assert_not_called()

    def test_stop_after_ready_never_sends_frame(self):
        (_,domain,_,_),complete=self.capture('stop-after-ready')
        self.assertEqual(self.f.release,b'');self.assertFalse(domain['release_attempted']);complete.assert_not_called()

    def test_dead_guardian_with_live_init_forces_original_cleanup_and_unknown(self):
        (_,domain,_,_),complete=self.capture('dies-after-release')
        self.assertEqual(domain['state'],'unknown');self.f.signals.assert_called_once();complete.assert_not_called()

    def test_unknown_guardian_result_cannot_promote_stopped_init_to_complete(self):
        (obs,domain,_,_),complete=self.capture('result-unknown')
        self.assertTrue(domain['namespace_init_absent']);self.assertEqual(domain['state'],'unknown')
        self.assertIsNotNone(obs['stop_reason']);complete.assert_called_once()

    def test_complete_v3_domain_and_rehashed_downgrade_or_emergency_reject(self):
        # The original complete v2 fixture supplies genuine fake-process raw
        # streams; only the guardian kernel observations are synthetic records.
        self.f.config['format']='protected-expense-launch/2';self.f.pin=digest(encoded(self.f.config))
        _,domain,stderr,status=self.f.run_case()
        operation=self.f.config['operation_id']+':'+self.f.root.name
        binding,guard=records(child=self.f.child,pin=self.f.pin,operation_id=operation,case_id=self.f.root.name)
        domain['format']='expense-case-domain/3';domain['guardian']=binding
        release=json.loads((self.f.root/'release-intent.json').read_bytes())
        release.update(guardian_ready_sha256=digest(guard['guardian-ready.json']),
            guardian_observation_sha256=digest(guard['guardian-observed.json']))
        release_raw=encoded(release);domain['release_intent_sha256']=digest(release_raw)
        streams={'stdout':(self.f.root/'stdout').read_bytes(),'stderr':stderr,'status':status}
        args=dict(pin=self.f.pin,operation_id=operation,case_id=self.f.root.name,
            release_frame=b'V4-PROTECTED-CHECKER\n',parse=json.loads,expected_version='3',expires_at=EXPIRY)
        namespace=(self.f.root/'namespace-observed.json').read_bytes()
        product.validate_domain(domain,namespace,release_raw,streams,guardian_records=guard,**args)
        downgraded=copy.deepcopy(domain);downgraded['format']='expense-case-domain/2';del downgraded['guardian']
        old_release={k:v for k,v in release.items() if not k.startswith('guardian_')}
        downgraded['release_intent_sha256']=digest(encoded(old_release))
        with self.assertRaises(ValueError):
            product.validate_domain(downgraded,namespace,encoded(old_release),streams,guardian_records=None,**args)
        broken=copy.deepcopy(guard);result=json.loads(broken['guardian-result.json']);result['reason']='parent_exit'
        broken['guardian-result.json']=encoded(result);domain['guardian']['files_sha256']['guardian-result.json']=digest(broken['guardian-result.json'])
        with self.assertRaises(ValueError):
            product.validate_domain(domain,namespace,release_raw,streams,guardian_records=broken,**args)

    def test_complete_original_v2_still_valid_and_cannot_downgrade_v3(self):
        self.f.config['format']='protected-expense-launch/2';self.f.pin=digest(encoded(self.f.config))
        with patch.object(product,'_guardian_start',side_effect=AssertionError('v2 must not acquire guardian')):
            obs,domain,stderr,status=self.f.run_case()
        raw={'stdout':(self.f.root/'stdout').read_bytes(),'stderr':stderr,'status':status}
        args=dict(pin=self.f.pin,operation_id=self.f.config['operation_id']+':'+self.f.root.name,
            case_id=self.f.root.name,release_frame=b'V4-PROTECTED-CHECKER\n',parse=json.loads)
        product.validate_domain(domain,(self.f.root/'namespace-observed.json').read_bytes(),
            (self.f.root/'release-intent.json').read_bytes(),raw,**args)
        with self.assertRaises(ValueError):
            product.validate_domain(domain,(self.f.root/'namespace-observed.json').read_bytes(),
                (self.f.root/'release-intent.json').read_bytes(),raw,expected_version='3',guardian_records={},expires_at=EXPIRY,**args)


class GuardianFinishTests(unittest.TestCase):
    def test_nonzero_actual_wait_rejects_zero_result_claim(self):
        handle=dict(pid=200,pidfd=1200,identity=GUARD,reaped=False,exit_code=None)
        launch=SimpleNamespace(read=Mock(side_effect=AssertionError('must reject wait before reading')))
        with patch.object(product,'os',SimpleNamespace(WNOHANG=1,waitpid=lambda *args:(200,512),waitstatus_to_exitcode=lambda _:2)), \
             patch.object(product,'time',SimpleNamespace(monotonic=lambda:100.0,sleep=lambda _:None)),self.assertRaises(ValueError):
            product._guardian_finish(handle,Path('/fixed'),110,launch)
        launch.read.assert_not_called();self.assertTrue(handle['reaped'])

    def test_complete_wait_binds_all_five_original_records(self):
        binding,raw=records();handle=dict(pid=200,pidfd=1200,identity=GUARD,reaped=False,exit_code=None)
        launch=SimpleNamespace(read=lambda path,*args:raw[path.name],parsed=json.loads,sha=digest)
        with patch.object(product,'os',SimpleNamespace(WNOHANG=1,waitpid=lambda *args:(200,0),waitstatus_to_exitcode=lambda _:0)), \
             patch.object(product,'time',SimpleNamespace(monotonic=lambda:100.0,sleep=lambda _:None)):
            self.assertEqual(product._guardian_finish(handle,Path('/fixed'),110,launch),binding)
