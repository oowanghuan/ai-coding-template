"""Prepared NOT_RUN: real isolated Store/Git flow plus mocked launch orchestration.

No native CLI, checker, receipt producer, remote stop observer or provider is
exercised by these tests. The flag alone is not an execution admission.
"""
import copy
import os
import unittest
from unittest.mock import Mock, patch

import test_bootstrap as fixture
import test_lite_intake as document_fixture
from framework.lite.console_native import ConsoleNativeExecution, UbuntuNativeLauncher, digest
from framework.lite.console_native_app import NativeConsoleApp
from framework.lite.console_transport import ConsoleTransport, public_result, request_payload
from framework.lite.native_task import PROFILE, REQUEST, PATHS, PROMPT
from framework.local.storage import atomic_json, fingerprint


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires exact admitted isolation; NOT_RUN')
class NativeFlowTests(unittest.TestCase):
    request = fixture.ConsoleBootstrapTests.request
    confirm = staticmethod(fixture.ConsoleBootstrapTests.confirm)

    def setUp(self):
        fixture.ConsoleBootstrapTests.setUp(self)
        self.controller = fixture.ConsoleBootstrapTests.bootstrap(self, fresh=True,
            task_profile=PROFILE, allowed_paths=list(PATHS))
        self.draft = self.controller.handle('draft', copy.deepcopy(REQUEST))
        self.handle = self.draft['handle']

    def authorized(self):
        self.confirm(self.controller, 'register')
        original = self.request(self.controller)
        original['payload']['decision_ref'] = 'fixture-native-finite-original-decision'
        self.controller.provide_authorization(handle=self.handle, original_request=original)
        self.confirm(self.controller, 'authorize')
        return original

    def test_fixed_code_draft_and_native_resources_do_not_grant_or_claim(self):
        view = self.controller.handle('describe', {})
        self.assertEqual(view['source'], 'native_task')
        self.assertEqual(view['fixed_request'], REQUEST)
        self.assertEqual(view['task_profile'], PROFILE)
        public_result('describe', view)
        wp = self.controller.original_provenance()['inputs']['registration']['payload']['work_package']
        self.assertEqual(wp['kind'], 'code')
        self.assertEqual(wp['allowed_paths'], PATHS)
        self.assertIsNone(wp['authorization_ref'])
        resources = self.controller.handle('resource-status', {})
        self.assertEqual(resources['source'], 'native_task')
        self.assertFalse(resources['execution_authorized'])
        public_result('resource-status', resources)
        self.assertEqual(self.store.inspect()['state']['snapshot']['assignments'], [])

    def test_original_cas_actor_scope_expiry_receipts_are_native(self):
        original = self.authorized()
        provenance = self.controller.original_provenance()['inputs']
        state = self.store.inspect()['state']
        registration = state['operations'][provenance['registration']['operation_id']]
        approval = state['operations'][original['operation_id']]
        self.assertEqual(registration['action'], 'register-native-task')
        self.assertEqual(approval['action'], 'authorize-native-task')
        self.assertEqual(approval['actor'], 'fixture-owner')
        self.assertEqual(original['expected_revision'], registration['revision'])
        self.assertEqual(approval['revision'], original['expected_revision'] + 1)
        grant = next(g for g in state['snapshot']['authorizations'] if g['id'] == approval['result']['authorization_ref'])
        self.assertEqual(grant['allowed_paths'], PATHS)
        self.assertEqual(grant['expires_at'], original['payload']['expires_at'])
        self.assertTrue(grant['id'].startswith('auth-native-'))
        self.assertEqual(state['deliveries'], {})
        self.assertEqual(state['snapshot']['assignments'], [])

    def test_default_disabled_and_collect_refuses_without_effects(self):
        self.authorized()
        before = self.state_path.read_bytes()
        original = self.controller.original_provenance()
        status = self.controller.handle('native-status', {'handle':self.handle})
        public_result('native-status', status)
        self.assertEqual(status['stage'], 'not_configured')
        self.assertFalse(status['can_execute']); self.assertFalse(status['can_collect'])
        for action in ('execute-native','collect-native'):
            with self.assertRaises(ValueError):
                self.controller.handle(action, {'handle':self.handle,'confirm':True})
        self.assertEqual(self.state_path.read_bytes(), before)
        self.assertEqual(self.controller.original_provenance(), original)

    def test_changed_browser_scope_goal_or_actor_is_rejected(self):
        for key,value in (('allowed_paths',['tests/']),('goal','other task'),('actor','owner')):
            altered=copy.deepcopy(REQUEST);altered[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                self.controller.handle('draft', altered)
        for action in ('native-status','execute-native','collect-native'):
            payload={'handle':self.handle, 'actor':'injected'}
            if action!='native-status':payload['confirm']=True
            with self.assertRaises(ValueError):request_payload(action,payload)

    def test_document_routes_cannot_execute_native_task(self):
        self.authorized()
        for action in ('execute-fixture','execution-status','quality-status'):
            payload={'handle':self.handle}
            if action=='execute-fixture':payload['confirm']=True
            with self.assertRaises(ValueError):self.controller.handle(action,payload)
        draft=self.controller.original_provenance()['inputs']['registration']['payload']
        with self.assertRaises(ValueError):
            self.store.change('register-document-task',draft,'fixture-owner',self.store.inspect()['state']['revision'],'wrong-document-action')

    def test_normal_restart_preserves_original_grant_and_disables_dependency(self):
        self.authorized();original=self.controller.original_provenance();before=self.state_path.read_bytes()
        self.controller.close()
        self.controller=fixture.ConsoleBootstrapTests.bootstrap(self,task_profile=PROFILE,allowed_paths=list(PATHS))
        self.assertEqual(self.controller.original_provenance(),original)
        self.assertEqual(self.state_path.read_bytes(),before)
        self.assertFalse(self.controller.handle('native-status',{'handle':self.handle})['invocation_available'])
        self.confirm(self.controller,'authorize')
        self.assertEqual(self.state_path.read_bytes(),before)

    def test_profile_cannot_change_on_reopen(self):
        self.controller.close()
        with self.assertRaises(ValueError):fixture.ConsoleBootstrapTests.bootstrap(self)

    def test_original_definition_drift_cannot_bind_old_grant_to_new_contract(self):
        self.authorized();execution=self.controller._execution
        initial=self.store.inspect()['state']
        execution._base()
        for field,value in (('objective','changed'),('baseline_sha','f'*40),('positive_criteria',['changed'])):
            altered=copy.deepcopy(initial)
            wp=next(w for w in altered['snapshot']['work_packages'] if w['id']==self.draft['wp_id'])
            wp[field]=value;atomic_json(self.state_path,altered)
            with self.subTest(field=field),self.assertRaises(ValueError):execution._base()
        atomic_json(self.state_path,initial)

    def test_actual_expired_request_does_not_create_native_grant(self):
        self.confirm(self.controller,'register');request=self.request(self.controller)
        request['payload']['expires_at']='2000-01-01T00:00:00Z'
        self.controller.provide_authorization(handle=self.handle,original_request=request)
        before=self.state_path.read_bytes()
        with self.assertRaises(ValueError):self.confirm(self.controller,'authorize')
        self.assertEqual(before,self.state_path.read_bytes())
        original=self.controller.original_provenance()['inputs']
        self.assertEqual(original['authorization'],request)
        self.assertIn('authorization',original['attempted'])

    def test_native_app_is_actual_bootstrap_caller_without_launcher_or_auto_authority(self):
        self.controller.close()
        with NativeConsoleApp(root=self.root,project_id=self.project,actor='fixture-owner',
                bootstrap_id='fixture-durable-console',artifact_root=self.artifacts) as app:
            self.assertEqual(app.handle('describe',{})['fixed_request'],REQUEST)
            self.assertFalse(app.handle('native-status',{'handle':self.handle})['configured'])
            with self.assertRaises(ValueError):app.bind_existing_worker(handle=self.handle)
            self.assertIsNone(app.original_provenance()['inputs']['authorization'])

    def test_legacy_document_default_remains_separate(self):
        self.controller.close()
        other=self.root.parent/'document-original';other.mkdir(mode=0o700)
        controller=fixture.ConsoleBootstrapTests.bootstrap(self,fresh=True,artifact_root=other,bootstrap_id='legacy-doc')
        status=controller.handle('draft',copy.deepcopy(document_fixture.REQUEST))
        self.assertEqual(status['source'],'synthetic_fixture');self.assertNotIn('task_profile',status)
        with self.assertRaises(ValueError):controller.handle('native-status',{'handle':status['handle']})

    def test_native_transport_response_loss_locks_mutation_but_allows_read(self):
        transport=ConsoleTransport(controller=self.controller,origin='http://127.0.0.1:18843',capability='a'*64,resources={'/':b'fixed'})
        transport.mark_delivery_unknown()
        import json
        def call(action,payload):
            body=json.dumps({'action':action,'payload':payload}).encode()
            return transport.handle_request('POST','/api/flow',[
                ('Host','127.0.0.1:18843'),('Origin','http://127.0.0.1:18843'),
                ('Authorization','Bearer '+'a'*64),('Content-Type','application/json'),('Content-Length',str(len(body)))],body)
        read=call('native-status',{'handle':self.handle})
        self.assertEqual(read['status'],200)
        result=json.loads(read['body'])['result']
        self.assertTrue(result['reconciliation_required']);self.assertFalse(result['can_collect'])
        self.assertNotIn('writable_phase',result)
        self.assertEqual(call('execute-native',{'handle':self.handle,'confirm':True})['status'],409)


class NativeMockOrchestrationTests(unittest.TestCase):
    """Mock-only orchestration; not a process/Store integration claim."""
    def make(self):
        flow={'handle':'a'*32,'binding':{'bootstrap_id':'native-mock','project_id':'mock'},'registration':None}
        obj=object.__new__(ConsoleNativeExecution)
        obj._flow_inputs=lambda:copy.deepcopy(flow);obj._flow_status=Mock()
        obj._blocked=False;obj.launcher=object();obj.executor=None;obj.store=Mock();obj.root='/mock-owned-project'
        obj.inputs=dict(format='console-native-execution/1',handle=flow['handle'],wp_id='WP-NATIVE-mock',
            registration_sha256='b'*64,authorization_sha256='c'*64,
            config=dict(worker_id='worker',session_id='session',actor='actor',launcher_binding='d'*64,lease_seconds=600),
            operations=[],observation=None)
        obj._preserve=Mock(return_value=True)
        return obj

    def test_claim_intent_is_durable_before_effect_and_unknown_prevents_replay(self):
        obj=self.make();observed=[]
        obj._base=lambda:({}, {'revision':1}, {'id':obj.inputs['wp_id']}, {})
        def fail(*args):
            observed.append(copy.deepcopy(obj.inputs))
            raise OSError('mock lost Store response')
        obj.store.change.side_effect=fail
        with self.assertRaises(OSError):obj.execute({'handle':'a'*32,'confirm':True})
        self.assertEqual(len(observed),1)
        self.assertFalse(observed[0]['operations'][0]['observed'])
        self.assertEqual(observed[0]['operations'][0]['request']['operation_id'],'console:native-mock:native:claim')
        with self.assertRaises(ValueError):obj.execute({'handle':'a'*32,'confirm':True})
        self.assertEqual(obj.store.change.call_count,1)

    def test_persistence_failure_cannot_reach_store(self):
        obj=self.make();obj._base=lambda:({}, {'revision':1}, {'id':obj.inputs['wp_id']}, {})
        obj._preserve.side_effect=OSError('mock persistence failed')
        with self.assertRaises(OSError):obj.execute({'handle':'a'*32,'confirm':True})
        obj.store.change.assert_not_called()
        self.assertFalse(obj.inputs['operations'][0]['observed'])

    def test_restored_unknown_attempt_remains_non_replayable(self):
        obj=self.make();obj._attempt('claim',dict(operation_id=obj._id('claim'),payload={},expected_revision=1))
        obj._blocked=False # restoration does not retain ephemeral flags
        obj._shape()
        with self.assertRaises(ValueError):obj.execute({'handle':'a'*32,'confirm':True})
        obj.store.change.assert_not_called()

    def test_collect_is_missing_not_fake_success_even_with_exit_zero(self):
        obj=self.make();obj.executor=Mock();obj.executor.result.return_value={'exit_code':0}
        before=copy.deepcopy(obj.inputs)
        with self.assertRaisesRegex(ValueError,'not implemented'):obj.collect({'handle':'a'*32,'confirm':True})
        obj.executor.result.assert_not_called();obj.store.change.assert_not_called()
        self.assertEqual(obj.inputs,before)

    def test_fixed_prompt_has_exact_root_paths_not_original_ambiguous_directory(self):
        self.assertIn('workspace ROOT, never in a nested sample directory',PROMPT)
        for path in PATHS:self.assertIn(path,PROMPT)
        self.assertEqual(len(digest(PROMPT.encode())),64)

    def test_fixed_launch_handoff_uses_original_authority_and_prompt_mock_only(self):
        obj=self.make();authority=dict(assignment_id='assignment',workspace_id='workspace',epoch=1,token=1)
        wp={'id':obj.inputs['wp_id'],'baseline_sha':'e'*40}
        obj._base=lambda:({}, {'revision':1}, wp, {})
        obj._authority=lambda state:copy.deepcopy(authority)
        claim_receipt={'original':'claim'}
        creds={key:authority[key] for key in ('assignment_id','epoch','token')}
        prepare_receipt=dict(action='start',revision=3,
            intent=fingerprint(dict(action='start',payload=creds,actor='actor')))
        obj.store.inspect.side_effect=[
            {'state':{'revision':2,'operations':{obj._id('claim'):claim_receipt}}},
            {'state':{'revision':4,'operations':{obj._id('prepare'):prepare_receipt},
                      'workspaces':{'workspace':{'state':'prepared'}}}}]
        executor=Mock();executor.selection={'model':None};executor.binding='f'*64
        def launch(**request):
            self.assertFalse(obj.inputs['operations'][-1]['observed'])
            self.assertEqual(request,obj.inputs['operations'][-1]['request'])
            self.assertEqual(request['authority'],authority)
            self.assertEqual(request['proposal']['stdin'],PROMPT)
            return dict(authority=authority,binding_sha256=executor.binding,stdin_sha256=digest(PROMPT.encode()),
                state='running',invocation_id='inv-'+'1'*64,intent_sha256='2'*64)
        executor.start.side_effect=launch
        obj._executor=lambda state:executor
        obj.status=Mock(return_value={'mock':'projection'})
        with patch('framework.lite.console_native.prepare') as prepare_call:
            self.assertEqual(obj.execute({'handle':'a'*32,'confirm':True}),{'mock':'projection'})
        prepare_call.assert_called_once()
        self.assertEqual([row['step'] for row in obj.inputs['operations']],['claim','prepare','launch'])
        self.assertTrue(all(row['observed'] for row in obj.inputs['operations']))
        executor.start.assert_called_once()
        with self.assertRaises(ValueError):obj.execute({'handle':'a'*32,'confirm':True})
        executor.start.assert_called_once()

    def test_browser_handle_cannot_select_another_native_task(self):
        obj=self.make()
        for method in (obj.execute,obj.collect):
            with self.assertRaises(ValueError):method({'handle':'b'*32,'confirm':True})
        obj.store.change.assert_not_called()

    def test_callable_or_boolean_cannot_replace_concrete_launcher(self):
        obj=self.make();obj.root='/not-used'
        for launcher in (True,lambda:None,'admitted'):
            with self.assertRaises(ValueError):
                obj.configure(worker_id='worker',session_id='session',actor='actor',launcher=launcher)
        obj.store.change.assert_not_called()

    def test_app_authorize_connects_only_fixed_worker_without_start(self):
        app=object.__new__(NativeConsoleApp);app._launcher=object()
        app._worker=dict(worker_id='worker',session_id='session',actor='actor')
        app._controller=Mock()
        result={'handle':'a'*32,'authorization':{'receipt_status':'committed'}}
        app._controller.handle.return_value=result
        self.assertEqual(app.handle('authorize',{'handle':'a'*32,'confirm':True}),result)
        app._controller.configure_native_execution.assert_called_once_with(**app._worker,launcher=app._launcher)
        self.assertEqual([call.args[0] for call in app._controller.handle.call_args_list],['authorize','status'])

    def test_app_bind_loss_propagates_without_retry_or_authorization_replacement(self):
        app=object.__new__(NativeConsoleApp);app._launcher=object()
        app._worker=dict(worker_id='worker',session_id='session',actor='actor');app._controller=Mock()
        app._controller.handle.return_value={'handle':'a'*32,'authorization':{'receipt_status':'committed'}}
        app._controller.configure_native_execution.side_effect=OSError('mock lost configuration save')
        with self.assertRaises(OSError):app.handle('authorize',{'handle':'a'*32,'confirm':True})
        app._controller.configure_native_execution.assert_called_once()
        app._controller.provide_authorization.assert_not_called()

    def test_restore_without_launcher_cannot_report_original_launch_as_not_started(self):
        obj=self.make();obj.launcher=None
        for step in ('claim','prepare','launch'):
            obj._attempt(step,{'operation_id':obj._id(step)})
            obj._observed({'original':step})
        obj._base=Mock(side_effect=ValueError('mock unavailable authority'))
        obj.store.inspect.return_value={'state':{}}
        result=obj.status({'handle':'a'*32})
        self.assertEqual(result['operation_id'],'console:native-mock:native:launch')
        self.assertEqual(result['process'],{'state':'unknown','exit_code':None})
        self.assertEqual(result['stage'],'blocked')
        self.assertTrue(result['reconciliation_required'])
        self.assertFalse(result['can_execute']);self.assertFalse(result['can_collect'])

    def test_transport_refuses_native_result_contradictions(self):
        obj=self.make();obj.inputs=None;obj.launcher=None
        view=obj.status({'handle':'a'*32})
        public_result('native-status',view)
        variants=[]
        bad=copy.deepcopy(view);bad['checks']={'status':'missing','passed':6,'total':6};variants.append(bad)
        bad=copy.deepcopy(view);bad['checks']={'status':'failed','passed':6,'total':6};variants.append(bad)
        bad=copy.deepcopy(view);bad['delivery']['observed']=True;variants.append(bad)
        bad=copy.deepcopy(view);bad['process']['state']='unknown';variants.append(bad)
        bad=copy.deepcopy(view);bad.update(configured=True,operation_id='original',invocation_available=True,can_execute=True,stage='running');variants.append(bad)
        for bad in variants:
            with self.subTest(bad=bad),self.assertRaises(ValueError):public_result('native-status',bad)
