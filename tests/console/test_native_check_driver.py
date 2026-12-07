"""Prepared NOT_RUN: owned Store/Git/Python fixture and original capture/reader.

Actual checker Popen and strong observer are explicitly synthetic. No bwrap,
provider, SSH, cgroup, listener or real containment/engineering acceptance.
"""
import copy
from datetime import datetime,timedelta,timezone
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

import test_native_completion as fixture
import test_native_check_result as result_fixture
import test_bootstrap as bootstrap_fixture
from framework.lite import native_check_driver as product
from framework.lite.console_bootstrap import ConsoleBootstrap
from framework.lite.console_native_app import NativeConsoleApp
from framework.lite.native_console import NativeConsoleSession
from framework.lite.console_fixture_launcher import FixtureConsoleSession
from framework.lite.console_transport import public_result
from framework.lite.native_task import PROFILE,PATHS
from framework.local.storage import fingerprint
from framework.adapters.native_service_recovery import NativeServiceRecoveryFactory
from framework.quality import expense_checker as checker


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires independently admitted owned-fixture domain')
class NativeCheckDriverTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.NativeCompletionTests('test_actual_same_task_higher_fence_restore_and_single_submission')
        self.addCleanup(self.f.doCleanups)
        # Defer ONLY the fixture's manual capture. The product driver must call
        # the real capture producer later under its original persisted intent.
        def deferred(controller,payload):
            self.sources=controller._execution.capture_bridge._sources.side_effect
            return None
        with patch.object(ConsoleBootstrap,'capture_native_inputs',autospec=True,side_effect=deferred):self.f.setUp()
        self.controller=self.f.controller;self.execution=self.f.execution
        source=patch.object(self.f.bridge,'_sources',side_effect=self.sources)
        source.start();self.addCleanup(source.stop)
        self.output=self.f.protected/'driver-output';self.output.mkdir(mode=0o700)
        self.caller_result=self.f.protected/'caller-result.json'
        for name,value in [('CAPTURES',self.f.bridge.export_root),('OUTPUT',self.output)]:
            item=patch.object(product.launcher,name,value);item.start();self.addCleanup(item.stop)
        item=patch.object(product,'CALLER_RESULT',self.caller_result);item.start();self.addCleanup(item.stop)
        created=datetime.now(timezone.utc)
        self.deployment=product.launcher.canonical(dict(format='native-protected-checker-deployment/1',
            launcher_sha256=product.LAUNCHER_SHA,checker_sha256=product.CHECKER_SHA,
            review_sha256=self.f.bridge.spec['checker_domain_review_sha256'],
            created_at=created.strftime('%Y-%m-%dT%H:%M:%SZ'),expires_at=(created+timedelta(seconds=150)).strftime('%Y-%m-%dT%H:%M:%SZ')))
        self.caller=product.ProtectedCheckerCaller(original_deployment_bytes=self.deployment,expected_sha256=product.digest(self.deployment))
        self.fixed=patch.object(self.caller,'_fixed');self.fixed.start();self.addCleanup(self.fixed.stop)
        self.started=Mock();item=patch.object(self.caller,'start',side_effect=self.started);item.start();self.addCleanup(item.stop)
        self.polled=Mock(return_value=None);item=patch.object(self.caller,'poll',side_effect=self.polled);item.start();self.addCleanup(item.stop)
        self.observer=Mock(side_effect=self.f.observer)
        self.factory=object.__new__(NativeServiceRecoveryFactory)
        self.factory.spec={'format':'synthetic-fixed-factory-fixture/1','review_sha256':'a'*64}
        self.factory.binding=fingerprint(self.factory.spec)
        self.factory_call=Mock(return_value=self.observer)
        item=patch.object(self.factory,'for_capture',side_effect=self.factory_call);item.start();self.addCleanup(item.stop)
        self.args=dict(caller=self.caller,recovery_factory=self.factory,**self.f.worker)
        self.controller.configure_native_check_driver(**self.args)

    def status(self):return self.controller.handle('native-status',{'handle':self.f.handle})
    def collect(self):return self.controller.handle('collect-native',{'handle':self.f.handle,'confirm':True})

    def produced(self,last='passed'):
        result=self.execution.inputs['observation']['result']
        producer=object.__new__(result_fixture.NativeCheckResultTests)
        producer.inputs=self.f.bridge.export_root/result['relative_path']/'inputs'
        producer.output=self.output/'expense-check';producer.result=result
        producer.fixture=SimpleNamespace(bridge=self.f.bridge)
        producer.cases=checker.parsed((producer.inputs/'acceptance-cases.json').read_bytes())['cases']
        producer.produce(last)
        value={'state':'observed','result_sha256':producer.pin}
        self.caller_result.write_bytes(product.launcher.canonical(value))
        self.polled.return_value=value
        return producer

    def test_first_collect_only_confirms_then_tick_captures_and_checks_without_relaunch(self):
        original=copy.deepcopy(self.execution.inputs['operations']);before=self.f.store.path.read_bytes()
        self.assertEqual(self.status()['stage'],'check_ready');self.assertTrue(self.status()['can_collect'])
        first=self.collect();public_result('collect-native',first)
        self.assertEqual(first['stage'],'checking');self.assertFalse(first['can_collect'])
        self.assertEqual(self.f.store.path.read_bytes(),before);self.assertIsNone(self.execution.inputs['observation']['attempt'])
        self.started.assert_not_called();self.polled.assert_not_called()
        with patch.object(self.f.launcher,'bind',side_effect=AssertionError('no second executor')),patch.object(self.execution.executor,'start',side_effect=AssertionError('no source relaunch')):
            self.assertTrue(self.controller.tick_native_checker());self.started.assert_called_once()
            self.assertIsNotNone(self.execution.inputs['observation']['result'])
            self.assertEqual(self.status()['stage'],'checking')
            self.produced();self.assertTrue(self.controller.tick_native_checker())
            self.assertEqual(self.status()['stage'],'completion_ready');self.observer.assert_not_called()
            completed=self.collect()
        self.assertEqual(completed['stage'],'submitted');self.assertFalse(completed['engineering_accepted'])
        self.assertEqual(self.execution.inputs['format'],'console-native-execution/3')
        self.assertEqual(self.execution.inputs['operations'],original);self.assertEqual(len(self.f.state()['deliveries']),1)
        self.assertEqual(self.observer.call_count,2)

    def test_status_and_repeated_confirmation_never_dispatch_again(self):
        self.collect()
        for _ in range(3):self.assertEqual(self.status()['stage'],'checking')
        self.started.assert_not_called();self.polled.assert_not_called()
        with self.assertRaises(ValueError):self.collect()
        self.controller.tick_native_checker()
        for _ in range(3):self.status();self.controller.tick_native_checker()
        self.started.assert_called_once()
        self.assertEqual(self.execution.inputs['checker']['attempt']['operation_id'],self.execution._id('check-driver'))

    def test_expired_original_grant_denies_first_intent_and_new_effects(self):
        grant=next(x for x in self.f.state()['snapshot']['authorizations'] if x['state']=='granted')
        before=self.controller.original_provenance()
        with patch.object(product,'now',return_value=grant['expires_at']):
            with self.assertRaises(ValueError):self.collect()
            self.assertFalse(self.status()['can_collect'])
        self.assertEqual(before,self.controller.original_provenance());self.started.assert_not_called()

    def test_original_service_expiry_clips_checker_registration(self):
        end=(datetime.now(timezone.utc)+timedelta(seconds=25)).strftime('%Y-%m-%dT%H:%M:%SZ')
        self.f.launcher.cgroup_deployment={'service':{'expires_at':end}}
        with patch('framework.adapters.native_cgroup.service_live') as live:
            self.collect();self.assertTrue(self.controller.tick_native_checker())
        request=self.execution.inputs['checker']['launch']
        self.assertEqual(request['source_expires_at'],end)
        self.assertLessEqual(product.launcher.timestamp(request['config']['expires_at']),product.launcher.timestamp(end))
        live.assert_called();self.started.assert_called_once()

    def test_grant_expiring_after_confirmation_retains_unknown_without_capture(self):
        grant=next(x for x in self.f.state()['snapshot']['authorizations'] if x['state']=='granted')
        self.collect();attempt=copy.deepcopy(self.execution.inputs['checker']['attempt'])
        with patch.object(product,'now',return_value=grant['expires_at']):
            self.assertFalse(self.controller.tick_native_checker())
        self.assertEqual(self.execution.inputs['checker']['attempt'],attempt)
        self.assertEqual(self.execution.inputs['checker']['failure'],'capture_unknown')
        self.assertIsNone(self.execution.inputs['observation']['attempt']);self.started.assert_not_called()

    def test_changed_trusted_dependency_does_not_adopt_new_review(self):
        self.factory.spec['review_sha256']='f'*64
        self.assertFalse(self.status()['can_collect'])
        with self.assertRaises(ValueError):self.collect()
        self.assertIsNone(self.execution.inputs['checker']['attempt']);self.started.assert_not_called()

    def test_capture_response_loss_keeps_original_attempt_and_no_checker(self):
        self.collect();original=self.f.bridge.materialize
        def lost(*args,**kwargs):original(*args,**kwargs);raise OSError('original capture reply lost')
        with patch.object(self.f.bridge,'materialize',side_effect=lost):self.assertFalse(self.controller.tick_native_checker())
        self.assertTrue(self.execution._blocked);self.assertIsNotNone(self.execution.inputs['observation']['attempt'])
        self.assertIsNone(self.execution.inputs['observation']['result']);self.started.assert_not_called()
        self.assertFalse(self.status()['can_collect'])

    def test_spawn_response_loss_is_sticky_and_tick_does_not_retry(self):
        self.started.side_effect=OSError('spawn might have happened');self.collect()
        self.assertFalse(self.controller.tick_native_checker())
        original=copy.deepcopy(self.execution.inputs['checker'])
        self.assertEqual(original['failure'],'launch_unknown');self.assertIsNotNone(original['launch'])
        for _ in range(2):self.controller.tick_native_checker()
        self.assertEqual(original,self.execution.inputs['checker']);self.started.assert_called_once()
        self.assertFalse(self.status()['can_collect'])

    def test_unknown_checker_never_configs_completion_or_recovers(self):
        self.collect();self.controller.tick_native_checker();self.polled.return_value={'state':'unknown','result_sha256':None}
        self.assertFalse(self.controller.tick_native_checker())
        self.assertEqual(self.execution.inputs['checker']['failure'],'checker_unknown')
        self.assertIsNone(self.execution.completion);self.observer.assert_not_called();self.assertEqual(self.f.state()['deliveries'],{})

    def test_business_failed_six_case_result_remains_failed_without_recovery(self):
        self.collect();self.controller.tick_native_checker();self.produced('failed');self.controller.tick_native_checker()
        value=self.status();self.assertEqual(value['stage'],'failed');self.assertEqual(value['checks'],dict(status='failed',passed=5,total=6))
        self.assertFalse(value['can_collect']);self.observer.assert_not_called();self.assertEqual(self.f.state()['deliveries'],{})

    def test_restart_original_pending_launch_never_resends(self):
        self.collect();self.controller.tick_native_checker();original=copy.deepcopy(self.execution.inputs['checker'])
        # Simulate abrupt controller disappearance: no orderly close update.
        self.execution.check_driver=None;self.controller.close()
        fresh=bootstrap_fixture.ConsoleBootstrapTests.bootstrap(self.f.fixture,task_profile=PROFILE,allowed_paths=list(PATHS))
        fresh.configure_native_execution(**self.f.worker,launcher=self.f.launcher)
        fresh.configure_native_capture(bridge=self.f.bridge)
        caller=product.ProtectedCheckerCaller(original_deployment_bytes=self.deployment,expected_sha256=product.digest(self.deployment))
        fresh.configure_native_check_driver(**dict(self.args,caller=caller))
        with patch.object(caller,'start',side_effect=AssertionError('no retry')):
            self.assertFalse(fresh.tick_native_checker())
        restored=fresh.original_provenance()['execution']['checker']
        self.assertEqual(restored['launch'],original['launch']);self.assertEqual(restored['attempt'],original['attempt'])
        self.assertEqual(restored['failure'],'checker_unknown');self.assertFalse(fresh.handle('native-status',{'handle':self.f.handle})['can_collect'])

    def test_restart_completed_submission_replays_without_new_grant_or_effect(self):
        self.collect();self.controller.tick_native_checker();self.produced();self.controller.tick_native_checker();self.collect()
        before=self.f.store.path.read_bytes();original=copy.deepcopy(self.execution.inputs['completion'])
        self.controller.close()
        fresh=bootstrap_fixture.ConsoleBootstrapTests.bootstrap(self.f.fixture,task_profile=PROFILE,allowed_paths=list(PATHS))
        fresh.configure_native_execution(**self.f.worker,launcher=self.f.launcher);fresh.configure_native_capture(bridge=self.f.bridge)
        caller=product.ProtectedCheckerCaller(original_deployment_bytes=self.deployment,expected_sha256=product.digest(self.deployment))
        fresh.configure_native_check_driver(**dict(self.args,caller=caller))
        with patch.object(caller,'poll',return_value=self.polled.return_value),\
                patch.object(caller,'start',side_effect=AssertionError('no relaunch')),\
                patch.object(product,'now',return_value='2099-01-01T00:00:00Z'),\
                patch('framework.lite.native_completion.now',return_value='2099-01-01T00:00:00Z'):
            self.assertTrue(fresh.tick_native_checker())
            state=fresh.handle('native-status',{'handle':self.f.handle})
        self.assertEqual(state['stage'],'submitted');self.assertFalse(state['can_collect'])
        self.assertEqual(fresh.original_provenance()['execution']['completion'],original)
        self.assertEqual(self.f.store.path.read_bytes(),before);self.assertEqual(self.observer.call_count,2)

    def test_persistence_failure_blocks_rebinding_and_cannot_publish_memory_success(self):
        original=self.execution._preserve
        def failed(value):
            if value.get('checker',{}).get('launch') is not None:raise OSError('fsync lost')
            return original(value)
        self.collect()
        with patch.object(self.execution,'_preserve',side_effect=failed):self.assertFalse(self.controller.tick_native_checker())
        self.started.assert_not_called();self.assertTrue(self.execution._blocked)
        self.assertEqual(self.status()['stage'],'blocked');self.assertFalse(self.status()['can_collect'])
        with self.assertRaises(ValueError):self.controller.configure_native_check_driver(**self.args)

    def test_real_facade_tick_is_after_request_and_not_part_of_get(self):
        app=object.__new__(NativeConsoleApp);app._controller=self.controller;app._worker=self.f.worker;app._checker_dependencies=None
        events=[];server=SimpleNamespace(handle_request=lambda:events.append('http.returned'))
        life=FixtureConsoleSession(controller=app,server=server,origin='http://127.0.0.1:18743',capability='a'*64,fixture=None,invoke=None)
        facade=NativeConsoleSession(life)
        facade.configure_check_driver(bridge=self.f.bridge,caller=self.caller,recovery_factory=self.factory)
        self.collect();self.started.side_effect=lambda request:events.append('checker.once')
        self.status();self.assertEqual(events,[])
        facade.serve_once(timeout_seconds=.01)
        self.assertEqual(events,['http.returned','checker.once'])
        self.assertEqual(self.execution.inputs['checker']['attempt']['state'],'attempted')

    def test_missing_dependency_and_provenance_downgrade_are_refused(self):
        from framework.lite.console_native import validate_native_transition
        original=copy.deepcopy(self.execution.inputs)
        for change in ({'caller':None},{'recovery_factory':None}):
            with self.subTest(change=next(iter(change))),self.assertRaises(ValueError):
                self.controller.configure_native_check_driver(**dict(self.args,**change))
        downgraded=copy.deepcopy(original);downgraded['format']='console-native-execution/1';del downgraded['checker'];del downgraded['completion']
        with self.assertRaises(ValueError):validate_native_transition(original,downgraded)
        changed=copy.deepcopy(original);changed['checker']['spec']['recovery_factory_binding']='f'*64
        with self.assertRaises(ValueError):validate_native_transition(original,changed)

    def test_ui_projection_cannot_claim_action_while_checking(self):
        value=self.collect();public_result('native-status',value)
        for change in ({'can_collect':True},{'can_execute':True},{'reconciliation_required':False},
                       {'process':{'state':'running','exit_code':None}}, {'checks':{'status':'passed','passed':6,'total':6}}):
            with self.subTest(change=change),self.assertRaises(ValueError):public_result('native-status',dict(value,**change))


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires independently admitted owned-file domain')
class ProtectedCheckerCallerTests(unittest.TestCase):
    """Real exclusive provenance files; process, pipes and clock explicitly fake."""
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name).resolve()
        for name in ('control','captures','output'):(self.root/name).mkdir(mode=0o700)
        values={'ROOT':self.root,'CONTROL':self.root/'control','CAPTURES':self.root/'captures',
            'OUTPUT':self.root/'output','CONFIG':self.root/'control/launch.json',
            'LAUNCHER':self.root/'control/checker-launcher.py'}
        for name,value in values.items():
            item=patch.object(product.launcher,name,value);item.start();self.addCleanup(item.stop)
        for name,value in {'CALLER_INTENT':self.root/'caller-intent.json','CALLER_RESULT':self.root/'caller-result.json',
                'CALLER_STREAMS':{name:self.root/('caller-'+name) for name in ('stdout','stderr')}}.items():
            item=patch.object(product,name,value);item.start();self.addCleanup(item.stop)
        raw=product.launcher.canonical(dict(format='native-protected-checker-deployment/1',
            launcher_sha256=product.LAUNCHER_SHA,checker_sha256=product.CHECKER_SHA,review_sha256='a'*64,
            created_at='2026-12-07T00:00:00Z',expires_at='2026-12-07T00:02:00Z'))
        self.caller=product.ProtectedCheckerCaller(original_deployment_bytes=raw,expected_sha256=product.digest(raw))
        self.addCleanup(self.caller.close)
        fixed=patch.object(self.caller,'_fixed');fixed.start();self.addCleanup(fixed.stop)
        config=dict(format='protected-expense-launch/1',operation_id='original-capture',
            capture_relative_path='capture-'+product.digest(product.launcher.canonical('original-capture')),
            capture_request_sha256='b'*64,capture_result_sha256='c'*64,capture_files_sha256='d'*64,
            input_manifest_sha256='e'*64,inputs_sha256={name:'f'*64 for name in product.launcher.INPUTS},
            checker_sha256=product.CHECKER_SHA,launcher_sha256=product.LAUNCHER_SHA,review_sha256='a'*64,
            created_at='2026-12-07T00:00:00Z',expires_at='2026-12-07T00:00:30Z')
        self.request=dict(caller_binding=self.caller.binding,config=config,
            config_sha256=product.digest(product.launcher.canonical(config)),source_expires_at=config['expires_at'])
        self.epoch=product.launcher.timestamp(config['created_at'])
        self.process=Mock();self.process.pid=12345
        self.process.stdout.fileno.return_value=101;self.process.stderr.fileno.return_value=102

    def owned(self):
        self.caller._request=copy.deepcopy(self.request);self.caller._process=self.process;self.caller._deadline=30
        product.launcher.save(product.CALLER_INTENT,product.launcher.canonical(self.request))

    def test_post_persistence_expiry_prevents_spawn_and_preserves_original_intent(self):
        with patch.object(product.time,'time',side_effect=[self.epoch+1,self.epoch+31]) as clock,\
                patch.object(product.launcher,'load') as loaded,patch.object(product.subprocess,'Popen') as spawn:
            with self.assertRaises(ValueError):self.caller.start(self.request)
        loaded.assert_called_once_with(self.request['config_sha256']);self.assertEqual(clock.call_count,2)
        spawn.assert_not_called()
        self.assertEqual(product.launcher.read(product.CALLER_INTENT),product.launcher.canonical(self.request))
        self.assertTrue(product.launcher.CONFIG.exists())
        with self.assertRaises(ValueError):self.caller.start(self.request)

    def test_expiry_terminates_original_handle_and_never_observes_success(self):
        self.owned();self.process.poll.return_value=None
        with patch.object(self.caller,'_drain'),patch.object(product.time,'time',return_value=self.epoch+31),\
                patch.object(product.time,'monotonic',return_value=31):
            self.assertIsNone(self.caller.poll(self.request))
        self.process.terminate.assert_called_once();self.assertTrue(self.caller._unknown)
        self.process.poll.return_value=-15;self.caller._eof={'stdout','stderr'}
        with patch.object(self.caller,'_drain'):value=self.caller.poll(self.request)
        self.assertEqual(value['state'],'unknown');self.assertTrue(value['reaped']);self.assertIsNone(value['result_sha256'])

    def test_cleanup_errors_keep_raw_without_eof_or_reap_claim(self):
        self.owned();self.process.poll.return_value=None
        self.process.terminate.side_effect=OSError('terminate');self.process.kill.side_effect=OSError('kill')
        self.process.wait.side_effect=OSError('wait');self.process.stdout.close.side_effect=OSError('close')
        self.caller._streams['stdout'].extend(b'original output');self.caller._seen['stdout']=15
        with patch.object(self.caller,'_drain'):self.caller.close()
        value=product.launcher.parsed(product.launcher.read(product.CALLER_RESULT))
        self.assertEqual(product.launcher.read(product.CALLER_STREAMS['stdout']),b'original output')
        self.assertEqual(value['state'],'unknown');self.assertFalse(value['reaped']);self.assertFalse(value['eof'])
        self.assertTrue(value['cleanup_errors']);self.assertIsNone(value['result_sha256'])
        self.process.stderr.close.assert_called_once()

    def test_bounded_raw_overflow_is_explicit_and_preserved(self):
        self.owned();self.process.poll.return_value=0
        chunks=[b'x'*65536 for _ in range(4)]+[b'overflow',b'']
        def read(fd,limit):
            self.assertEqual(limit,65536)
            return chunks.pop(0) if fd==101 else b''
        with patch.object(product.os,'read',side_effect=read):
            self.caller._drain();self.caller._drain();self.caller._drain()
        self.assertTrue(self.caller._unknown);self.assertEqual(self.caller._seen['stdout'],262152)
        value=self.caller.poll(self.request)
        self.assertEqual(value['streams']['stdout'],dict(sha256=product.digest(b'x'*262144),size=262144,observed_size=262152,truncated=True))
        self.assertEqual(value['state'],'unknown');self.assertEqual(len(product.launcher.read(product.CALLER_STREAMS['stdout'],262144)),262144)

    def test_reopen_without_original_returned_process_is_unknown_not_new_launch(self):
        product.launcher.save(product.CALLER_INTENT,product.launcher.canonical(self.request))
        with patch.object(product.subprocess,'Popen') as spawn:
            with self.assertRaises(ValueError):self.caller.poll(self.request)
        spawn.assert_not_called();self.assertFalse(product.CALLER_RESULT.exists())

    def test_original_grant_and_deployment_window_cannot_be_extended(self):
        for change in ({'expires_at':'2026-12-07T00:00:31Z'}, {'inputs_sha256':list(product.launcher.INPUTS)}):
            altered=copy.deepcopy(self.request);altered['config'].update(change)
            altered['config_sha256']=product.digest(product.launcher.canonical(altered['config']))
            with self.subTest(change=change),self.assertRaises(ValueError):product.validate_launch(altered,self.caller.spec)
