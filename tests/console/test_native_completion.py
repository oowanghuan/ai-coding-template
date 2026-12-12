"""Prepared NOT_RUN. Real owned Store/Git/console/capture/handoff/submit;
one fixed Python child only, synthetic strong observer and fake checker tool.
No native CLI, bwrap, cgroup, provider, server or engineering acceptance proof.
"""
import copy
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_native_flow as flow_fixture
import test_native_check_result as result_fixture
import test_bootstrap as bootstrap_fixture
from framework.adapters.reconciliation import RecoveryController
from framework.core.protocol import load_json
from framework.lite import native_completion as completion
from framework.lite import native_capture as capture
from framework.lite.console_native import UbuntuNativeLauncher, validate_native_transition
from framework.lite.console_native_app import NativeConsoleApp
from framework.lite.native_task import PROFILE, PATHS, PROMPT
from framework.local import handoff
from framework.local.storage import canonical, fingerprint, atomic_json
from framework.quality import expense_checker as checker

ROOT=Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires exact admitted isolated fixture')
class NativeCompletionTests(unittest.TestCase):
    def setUp(self):
        self.fixture=flow_fixture.NativeFlowTests('test_fixed_code_draft_and_native_resources_do_not_grant_or_claim')
        self.addCleanup(self.fixture.doCleanups);self.fixture.setUp();self.fixture.authorized()
        self.controller=self.fixture.controller;self.root=self.fixture.root;self.store=self.fixture.store
        self.handle=self.fixture.handle
        sample=load_json(ROOT/'examples/protocol/in-progress.json')
        worker=copy.deepcopy(sample['workers'][0]);worker.update(principal='native-fixture-author',
            role_refs=['role-owner'],capabilities=['code'],state='available',quota='available')
        provider=copy.deepcopy(next(r for r in sample['providers'] if r['id']==worker['provider_ref']))
        provider['adapter']='codex'
        session=copy.deepcopy(next(r for r in sample['sessions'] if r['worker_ref']==worker['id']))
        self.worker=dict(worker_id=worker['id'],session_id=session['id'],actor=worker['principal'])
        state=self.state()
        self.store.change('register-worker',dict(worker=worker,provider=provider,host=state['snapshot']['hosts'][0],session=session),
            'fixture-owner',state['revision'],'completion-fixture-worker')
        resource=dict(agent_tool='codex',model_provider='fixture-provider',model=None,credential_ref='opaque-fixture')
        runtime=dict(worker_id=worker['id'],quota_group='fixture-quota',auth_identity='synthetic',mode='dedicated',
            authenticated=True,authorized=True,resource=resource)
        self.store.change('enable-lifecycle',dict(workers=[runtime],policy={}),
            'fixture-owner',self.state()['revision'],'completion-fixture-runtime')
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.protected=Path(temp.name).resolve()
        for name in ('journal','reservations','captures'): (self.protected/name).mkdir(mode=0o700)
        python=str(Path(sys.executable).resolve())
        self.launcher=UbuntuNativeLauncher(project_root=self.root,host_id=worker['host_ref'],
            selection=dict(adapter_id='codex',quota_group='fixture-quota',**resource),
            argv=[python,'-I','-B','-S','-c',"from pathlib import Path;Path('expense_summary.py').write_text('# owned fixture only\\n');print('original fixture')"],
            environment={'PATH':'/usr/bin:/bin'},pinned_files={python:hashlib.sha256(Path(python).read_bytes()).hexdigest()},
            journal_root=self.protected/'journal',reservation_root=self.protected/'reservations')
        self.controller.configure_native_execution(**self.worker,launcher=self.launcher)
        self.controller.handle('execute-native',dict(handle=self.handle,confirm=True))
        self.execution=self.controller._execution;executor=self.execution.executor
        self.addCleanup(self.stop_owned,executor)
        deadline=time.monotonic()+8
        while True:
            _,record=self.execution._record(self.state())
            if record['state'] not in ('running','launch_intent'):break
            if time.monotonic()>deadline:self.fail('fixed child did not finish')
            time.sleep(.01)
        self.assertEqual(record['exit_code'],0)
        self.record=record
        self.bridge=capture.NativeCaptureBridge(project_root=self.root,export_root=self.protected/'captures',
            oracle_bytes=(ROOT/'tests/quality/fixtures/expense-cases.json').read_bytes(),
            checker_domain_review_bytes=b'SYNTHETIC review; no admission',
            checker_domain_review_sha256=capture.digest(b'SYNTHETIC review; no admission'))
        raw={name:canonical({'synthetic':name}) for name in capture.DOMAIN_NAMES}
        registration=dict(invocation_id=record['invocation_id'],binding_sha256=executor.binding,
            intent_sha256=record['intent_sha256'],authority=record['authority'],workspace=str(executor.cwd))
        observation=dict(format='native-cgroup-observation/1',registration=registration,
            registration_sha256=capture.digest(canonical(registration)),domain_identity={'device':1,'inode':2},
            evidence_sha256=capture.digest(canonical({k:capture.digest(v) for k,v in raw.items()})),
            original_domain_empty=True,original_domain_removed=True,writer_stop_confirmed=False,
            external_effects='unverified',execution_admitted=False)
        source=dict(record=record,descriptor=canonical(dict(argv=list(executor.argv),cwd=str(executor.cwd),
            environment=executor.environment,pins=executor.pins,selection=executor.selection,launch_domain=executor.launch_domain)),
            logs={name:(executor.root/(record['invocation_id']+'.'+name)).read_bytes() for name in ('stdout','stderr')},
            observation=canonical(observation),domain_raw=raw,originals={
                'launch-config.json':b'SYNTHETIC','launches.json':b'SYNTHETIC','stdin.txt':PROMPT.encode(),
                'launch-review.json':b'SYNTHETIC','invocation-record.json':(executor.root/(record['invocation_id']+'.json')).read_bytes()})
        with patch.object(self.bridge,'_sources',side_effect=lambda *args:copy.deepcopy(source)):
            self.controller.configure_native_capture(bridge=self.bridge)
            self.captured=self.controller.capture_native_inputs(dict(handle=self.handle,confirm=True))
        self.capture_request=self.execution.inputs['observation']['attempt']
        self.recovery=RecoveryController(executor,observer=self.observer)

    def state(self):return self.store.inspect()['state']

    def stop_owned(self,executor):
        for live in list(executor._live.values()):
            live['stop'].set();live['thread'].join(8)
            self.assertFalse(live['thread'].is_alive())

    @staticmethod
    def observer(request):
        return dict(format='provider-recovery-observation/1',request_sha256=fingerprint(request),
            writers='sealed_and_stopped',external_effects='confirmed_absent',
            evidence_ref='SYNTHETIC strong observer, not native admission',evidence_sha256='a'*64)

    def configure(self,last='passed'):
        # Reuse the real checker file producer with explicit fake bwrap outputs;
        # no independently tested program or native domain is asserted.
        producer=object.__new__(result_fixture.NativeCheckResultTests)
        producer.inputs=self.bridge.export_root/self.captured['relative_path']/'inputs'
        producer.output=self.protected/'checker-output';producer.result=self.captured
        producer.fixture=SimpleNamespace(bridge=self.bridge)
        producer.cases=checker.parsed((producer.inputs/'acceptance-cases.json').read_bytes())['cases']
        producer.produce(last)
        self.reader=producer.reader;self.result_pin=producer.pin
        return self.bind()

    def bind(self):
        return self.controller.configure_native_completion(reader=self.reader,recovery=self.recovery,
            expected_result_sha256=self.result_pin,recovery_review_sha256='a'*64,**self.worker)

    def collect(self):return self.controller.handle('collect-native',dict(handle=self.handle,confirm=True))

    def test_actual_same_task_higher_fence_restore_and_single_submission(self):
        self.configure();launch=copy.deepcopy(self.execution.inputs['operations'])
        status=self.collect();state=self.state()
        self.assertEqual(status['stage'],'submitted');self.assertTrue(status['delivery']['submitted'])
        self.assertFalse(status['engineering_accepted']);self.assertEqual(status['checks']['passed'],6)
        self.assertEqual(self.execution.inputs['operations'],launch)
        steps=self.execution.inputs['completion']['steps'];self.assertEqual([r['step'] for r in steps],list(completion.STEPS))
        delivered=state['deliveries'][self.execution.inputs['wp_id']]
        self.assertGreater(delivered['token'],self.record['authority']['token'])
        self.assertEqual(delivered['sha256'],self.captured['artifact_sha256'])
        self.assertEqual(len(state['deliveries']),1)
        before=self.store.path.read_bytes();again=self.collect()
        self.assertEqual(again['stage'],'submitted');self.assertEqual(before,self.store.path.read_bytes())

    def test_determinate_failed_checks_do_not_reconcile_or_claim(self):
        self.configure('failed');before=self.store.path.read_bytes()
        status=self.collect();self.assertEqual(status['checks'],dict(status='failed',passed=5,total=6))
        self.assertEqual(len(self.execution.inputs['completion']['steps']),1)
        self.assertEqual(before,self.store.path.read_bytes());self.assertEqual(self.state()['deliveries'],{})

    def test_missing_or_unverifiable_checker_cannot_recover(self):
        self.configure('unverifiable');before=self.store.path.read_bytes()
        with self.assertRaises(ValueError):self.collect()
        self.assertEqual(before,self.store.path.read_bytes())
        rows=self.execution.inputs['completion']['steps'];self.assertEqual(len(rows),1);self.assertFalse(rows[0]['observed'])
        with self.assertRaises(ValueError):self.collect()

    def test_unresolved_observer_leaves_original_attempt_without_retry(self):
        self.configure();self.recovery.observer=lambda request:dict(self.observer(request),writers='main_process_exited')
        with self.assertRaises(ValueError):self.collect()
        rows=copy.deepcopy(self.execution.inputs['completion']['steps'])
        self.assertEqual(rows[-1]['step'],'reconcile');self.assertFalse(rows[-1]['observed'])
        self.recovery.observer=self.observer
        with patch.object(self.recovery,'reconcile',side_effect=AssertionError('no retry')),self.assertRaises(ValueError):self.collect()
        self.assertEqual(rows,self.execution.inputs['completion']['steps'])

    def test_reconciliation_lost_response_adopts_only_original_committed_receipt(self):
        self.configure();original=self.recovery.reconcile
        def lost(**kwargs):original(**kwargs);raise OSError('lost original response')
        with patch.object(self.recovery,'reconcile',side_effect=lost),self.assertRaises(OSError):self.collect()
        self.assertFalse(self.execution.inputs['completion']['steps'][-1]['observed'])
        with patch.object(self.recovery,'reconcile',side_effect=AssertionError('never retry')):
            self.assertEqual(self.collect()['stage'],'submitted')

    def test_claim_lost_response_keeps_one_assignment_and_original_payload(self):
        self.configure();original=self.execution.store.change
        def lost(action,*args,**kwargs):
            result=original(action,*args,**kwargs)
            if action=='claim':raise OSError('lost claim response')
            return result
        with patch.object(self.execution.store,'change',side_effect=lost),self.assertRaises(OSError):self.collect()
        row=copy.deepcopy(self.execution.inputs['completion']['steps'][-1]);count=len(self.state()['snapshot']['assignments'])
        self.assertEqual(row['step'],'claim');self.assertEqual(self.collect()['stage'],'submitted')
        self.assertEqual(len(self.state()['snapshot']['assignments']),count)
        self.assertEqual(row['request'],self.execution.inputs['completion']['steps'][2]['request'])

    def test_partial_restore_start_receipt_is_not_a_complete_handoff(self):
        self.configure();original=handoff.prepare
        def partial(root,credentials,actor,revision,operation):
            original(root,credentials,actor,revision,operation)
            raise OSError('before restored checkpoint publication')
        with patch.object(handoff,'prepare_handoff',side_effect=partial),self.assertRaises(OSError):self.collect()
        with patch.object(handoff,'prepare_handoff',side_effect=AssertionError('no replay')),self.assertRaises(ValueError):self.collect()
        self.assertEqual(self.state()['deliveries'],{})

    def test_complete_restore_lost_response_can_be_observed_without_rewriting(self):
        self.configure();original=handoff.prepare_handoff
        def lost(*args):original(*args);raise OSError('lost complete restore response')
        with patch.object(handoff,'prepare_handoff',side_effect=lost),self.assertRaises(OSError):self.collect()
        with patch.object(handoff,'prepare_handoff',side_effect=AssertionError('no rewrite')):
            self.assertEqual(self.collect()['stage'],'submitted')

    def test_submit_response_loss_keeps_one_original_delivery(self):
        self.configure();original=self.execution.store.change
        def lost(action,*args,**kwargs):
            result=original(action,*args,**kwargs)
            if action=='submit':raise OSError('lost submit response')
            return result
        with patch.object(self.execution.store,'change',side_effect=lost),self.assertRaises(OSError):self.collect()
        before=self.store.path.read_bytes()
        with patch.object(self.execution.store,'change',side_effect=AssertionError('no duplicate write')):
            self.assertEqual(self.collect()['stage'],'submitted')
        self.assertEqual(before,self.store.path.read_bytes())

    def test_new_write_needs_current_finite_grant_but_completed_replay_does_not(self):
        self.configure();self.collect();before=self.store.path.read_bytes()
        with patch.object(completion,'now',return_value='2099-01-01T00:00:00Z'), \
             patch('framework.local.store.now',return_value='2099-01-01T00:00:00Z'):
            self.assertEqual(self.collect()['stage'],'submitted')
        self.assertEqual(before,self.store.path.read_bytes())

    def test_expired_grant_blocks_new_reconciliation(self):
        self.configure();before=self.store.path.read_bytes()
        with patch.object(completion,'now',return_value='2099-01-01T00:00:00Z'),self.assertRaises(ValueError):self.collect()
        self.assertEqual(before,self.store.path.read_bytes())
        self.assertEqual(len(self.execution.inputs['completion']['steps']),1)

    def test_current_original_invocation_unknown_cannot_bypass_button_through_collect(self):
        self.configure();before=self.store.path.read_bytes()
        path=self.execution.executor._path(self.record['invocation_id'])
        changed=copy.deepcopy(self.record);changed.update(state='outcome_unknown',exit_code=None)
        path.write_bytes(canonical(changed))
        with self.assertRaises(ValueError):self.collect()
        self.assertEqual(before,self.store.path.read_bytes())
        self.assertEqual(len(self.execution.inputs['completion']['steps']),1)

    def test_paused_budget_and_replaced_grant_block_new_effect(self):
        self.configure();state=self.state()
        for key,value in (('paused',True),('budget','exhausted')):
            changed=copy.deepcopy(state);changed['snapshot']['project'][key]=value;atomic_json(self.store.path,changed)
            with self.subTest(key=key),self.assertRaises(ValueError):self.collect()
            self.assertEqual(self.state()['deliveries'],{})
            atomic_json(self.store.path,state)

    def test_changed_artifact_after_restoration_cannot_submit(self):
        self.configure();original=handoff.prepare_handoff
        def altered(*args):
            result=original(*args);state=self.state();assignment=next(a for a in state['snapshot']['assignments'] if a['id']==args[1]['assignment_id'])
            (self.root/state['workspaces'][assignment['workspace_id']]['path']/'expense_summary.py').write_text('changed')
            return result
        with patch.object(handoff,'prepare_handoff',side_effect=altered),self.assertRaises(ValueError):self.collect()
        self.assertEqual(self.state()['deliveries'],{})

    def test_persistence_failure_is_before_effect_and_cannot_be_retried_in_memory(self):
        self.configure();before=self.store.path.read_bytes()
        with patch.object(self.execution,'_preserve',side_effect=OSError('original journal unavailable')),self.assertRaises(OSError):self.collect()
        with self.assertRaises(ValueError):self.collect()
        self.assertEqual(before,self.store.path.read_bytes())

    def test_failed_committed_result_adoption_never_projects_unpersisted_resolution(self):
        self.configure();original=self.execution._preserve
        def lose_adoption(value):
            rows=value['completion']['steps']
            if rows and rows[-1]['step']=='reconcile' and rows[-1]['observed']:
                raise OSError('failed result-adoption persistence')
            return original(value)
        with patch.object(self.execution,'_preserve',side_effect=lose_adoption),self.assertRaises(OSError):self.collect()
        self.assertTrue(self.execution.inputs['completion']['steps'][-1]['observed'])  # Untrusted in-memory advance.
        persisted=self.controller.original_provenance()['execution']['completion']['steps'][-1]
        self.assertEqual(persisted['step'],'reconcile');self.assertFalse(persisted['observed'])
        state=self.state();old=state['workspaces'][self.record['authority']['workspace_id']]
        self.assertIn('reconciliation',old['run'])  # Real committed receipt is preserved, not erased.
        status=self.controller.handle('native-status',{'handle':self.handle})
        self.assertEqual(status['stage'],'blocked');self.assertTrue(status['reconciliation_required'])
        self.assertFalse(status['can_collect']);self.assertFalse(status['can_execute'])
        with self.assertRaises(ValueError):self.collect()
        with self.assertRaises(ValueError):self.bind()
        with self.assertRaises(ValueError):self.collect()
        self.assertEqual(self.state(),state)

    def test_version_downgrade_spec_change_and_attempt_deletion_rejected(self):
        self.configure();configured=copy.deepcopy(self.execution.inputs)
        prior=copy.deepcopy(configured);prior['format']='console-native-execution/1';prior.pop('completion')
        validate_native_transition(prior,configured)
        with self.assertRaises(ValueError):validate_native_transition(configured,prior)
        changed=copy.deepcopy(configured);changed['completion']['spec']['result_sha256']='0'*64
        with self.assertRaises(ValueError):validate_native_transition(configured,changed)
        self.recovery.observer=lambda request:None
        with self.assertRaises(ValueError):self.collect()
        with self.assertRaises(ValueError):validate_native_transition(self.execution.inputs,configured)

    def test_reopen_binds_same_dependencies_and_never_relaunches(self):
        self.configure();self.collect();original=self.controller.original_provenance();self.controller.close()
        self.controller=bootstrap_fixture.ConsoleBootstrapTests.bootstrap(self.fixture,task_profile=PROFILE,allowed_paths=list(PATHS))
        self.execution=self.controller._execution
        self.controller.configure_native_execution(**self.worker,launcher=self.launcher)
        self.controller.configure_native_capture(bridge=self.bridge)
        executor,_=self.execution._record(self.state())
        self.recovery=RecoveryController(executor,observer=self.observer)
        self.bind();self.assertEqual(self.controller.original_provenance(),original)
        with patch.object(executor,'start',side_effect=AssertionError('no relaunch')):
            self.assertEqual(self.collect()['stage'],'submitted')

    def test_trusted_app_forwards_exact_dependencies_without_new_public_route(self):
        from unittest.mock import Mock
        app=object.__new__(NativeConsoleApp);app._controller=Mock()
        args=dict(reader=object(),recovery=object(),expected_result_sha256='b'*64,
            recovery_review_sha256='a'*64,**self.worker,lease_seconds=600)
        app.configure_completion(**args)
        app._controller.configure_native_completion.assert_called_once_with(**args)
        app._controller.handle.assert_not_called()

    def test_completion_ready_preserves_unresolved_source_and_dto_only_allows_exact_case(self):
        from framework.lite.console_transport import public_native
        status=self.configure()
        self.assertEqual(status['stage'],'completion_ready');self.assertTrue(status['can_collect'])
        self.assertTrue(status['reconciliation_required']);self.assertFalse(status['can_execute'])
        public_native(status)
        changes=({'stage':'blocked'},{'process':{'state':'exited','exit_code':1}},
                 {'checks':{'status':'failed','passed':5,'total':6}}, {'checks':{'status':'passed','passed':0,'total':0}},
                 {'reconciliation_required':False},{'can_execute':True}, {'invocation_available':False})
        for change in changes:
            with self.subTest(change=change),self.assertRaises(ValueError):public_native(dict(status,**change))

    def test_pending_complete_effect_read_does_not_mutate_provenance_or_enable_button(self):
        self.configure();original=self.recovery.reconcile
        def lost(**kwargs):original(**kwargs);raise OSError('lost original response')
        with patch.object(self.recovery,'reconcile',side_effect=lost),self.assertRaises(OSError):self.collect()
        before=self.controller.original_provenance();state=self.store.path.read_bytes()
        status=self.controller.handle('native-status',{'handle':self.handle})
        self.assertFalse(status['can_collect']);self.assertTrue(status['reconciliation_required'])
        self.assertEqual(before,self.controller.original_provenance());self.assertEqual(state,self.store.path.read_bytes())
