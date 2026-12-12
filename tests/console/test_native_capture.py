"""Prepared NOT_RUN capture tests.

Real owned Store/Git/checkpoint and one fixed local Python fixture are used only
in a future admitted test domain. Native cgroup/launch observations are explicit
synthetic fixtures; no Ubuntu CLI, cgroup, checker child, recovery or submit runs.
The real checker INPUT parser is exercised, never its execution entry point.
"""
import copy
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import test_store_binding as fixtures
import test_lifecycle as clock_fixture
import test_native_cgroup as domain_fixture
import test_bootstrap as bootstrap_fixture
from framework.lite import native_capture as capture
from framework.lite.console_native import ConsoleNativeExecution
from framework.lite.console_bootstrap import ConsoleBootstrap
from framework.lite.console_native_app import NativeConsoleApp
from framework.lite.native_task import PROMPT, PROFILE, PATHS
from framework.local.storage import canonical, fingerprint, atomic_json
from framework.quality import expense_checker

ORACLE=Path(__file__).resolve().parents[1]/'quality/fixtures/expense-cases.json'


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires exact admitted isolation; NOT_RUN')
class NativeCaptureTests(unittest.TestCase):
    initial=fixtures.StoreBindingTests.initial
    state=fixtures.StoreBindingTests.state
    change=fixtures.StoreBindingTests.change
    result=fixtures.StoreBindingTests.result
    enable=fixtures.StoreBindingTests.enable
    event=fixtures.StoreBindingTests.event
    claim=fixtures.StoreBindingTests.claim
    bound=fixtures.StoreBindingTests.bound
    start=fixtures.StoreBindingTests.start
    finish=fixtures.StoreBindingTests.finish
    stop_owned=fixtures.StoreBindingTests.stop_owned

    def setUp(self):
        fixtures.StoreBindingTests.setUp(self)
        patch('framework.local.handoff.now',return_value=clock_fixture.AT).start()
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.exports=Path(temp.name).resolve()
        self.bridge=capture.NativeCaptureBridge(project_root=self.root,export_root=self.exports,
            oracle_bytes=ORACLE.read_bytes(),checker_domain_review_bytes=b'SYNTHETIC external review, NOT admission',
            checker_domain_review_sha256=capture.digest(b'SYNTHETIC external review, NOT admission'))
        self.flow={'handle':'fixed-original-handle','binding':{'bootstrap_id':'capture-fixture'}}

    def finished(self):
        # This is an owned local fixture, NOT the native task or six-case oracle.
        job=self.bound(program="from pathlib import Path;Path('expense_summary.py').write_text('# fixed capture fixture\\n');print('original raw stdout')")
        job['request']['prompt']=PROMPT
        self.finish(job,self.start(job))
        executor=job['executor'];record=executor.status(invocation_id=next(job['journal'].glob('inv-*.json')).stem)
        descriptor=canonical(dict(argv=list(executor.argv),cwd=str(executor.cwd),environment=executor.environment,
            pins=executor.pins,selection=executor.selection,launch_domain=executor.launch_domain))
        domain_raw={name:canonical({'synthetic_original':name}) for name in capture.DOMAIN_NAMES}
        registration=dict(invocation_id=record['invocation_id'],binding_sha256=executor.binding,
            intent_sha256=record['intent_sha256'],authority=record['authority'],workspace=str(executor.cwd))
        observed=dict(format='native-cgroup-observation/1',registration=registration,
            registration_sha256=capture.digest(canonical(registration)),domain_identity={'device':1,'inode':2},
            evidence_sha256=capture.digest(canonical({k:capture.digest(v) for k,v in domain_raw.items()})),
            original_domain_empty=True,original_domain_removed=True,writer_stop_confirmed=False,
            external_effects='unverified',execution_admitted=False)
        self.source=dict(record=record,descriptor=descriptor,
            logs={name:(job['journal']/(record['invocation_id']+'.'+name)).read_bytes() for name in ('stdout','stderr')},
            observation=canonical(observed),domain_raw=domain_raw,
            originals={'launch-config.json':b'SYNTHETIC launch config','launches.json':b'SYNTHETIC reservation',
                       'stdin.txt':PROMPT.encode(),'launch-review.json':b'SYNTHETIC source review',
                       'invocation-record.json':(executor.root/(record['invocation_id']+'.json')).read_bytes()})
        state=self.state();rows=[]
        for step,action in [('claim','claim'),('prepare','start')]:
            operation_id,receipt=next((key,value) for key,value in state['operations'].items() if value['action']==action)
            rows.append(dict(step=step,request={'operation_id':operation_id},observed=True,receipt_sha256=fingerprint(receipt)))
        self.operations=rows
        # Mock only actual native OS observation, not preservation/Store/Git.
        self.source_patch=patch.object(self.bridge,'_sources',side_effect=lambda *args:copy.deepcopy(self.source))
        self.source_patch.start();self.addCleanup(self.source_patch.stop)
        return executor,record

    def request(self,executor,record):
        return self.bridge.preview(executor,record,operation_id='console:capture-fixture:native:capture',
            preservation_operation_id='console:capture-fixture:native:preserve',flow=self.flow,operations=self.operations)

    def save(self,executor,record,request=None):
        request=request or self.request(executor,record)
        return request,self.bridge.materialize(executor,record,request=request,flow=self.flow,operations=self.operations)

    def test_actual_preservation_and_exact_eight_parser_inputs(self):
        executor,record=self.finished();request,result=self.save(executor,record)
        root=self.exports/result['relative_path'];inputs=root/'inputs'
        self.assertEqual({p.relative_to(inputs).as_posix() for p in inputs.rglob('*') if p.is_file()},capture.INPUT_NAMES)
        with patch.object(expense_checker,'INPUT',inputs),patch.object(expense_checker.subprocess,'Popen',side_effect=AssertionError('no checker child')):
            value,files,cases=expense_checker.load_manifest(result['input_manifest_sha256'])
        self.assertEqual(value['invocation_id'],record['invocation_id']);self.assertEqual(len(files),8);self.assertEqual(len(cases),6)
        state=self.state();assignment=next(a for a in state['snapshot']['assignments'] if a['id']==record['authority']['assignment_id'])
        self.assertEqual(assignment['state'],'revoked')
        workspace=state['workspaces'][record['authority']['workspace_id']]
        self.assertEqual(workspace['state'],'unknown');self.assertTrue(workspace['run']['unknown_operations'])
        self.assertEqual(state['deliveries'],{})
        self.assertFalse(result['checker_executed']);self.assertFalse(result['writer_stop_confirmed'])
        self.assertEqual((root/'provenance/stdout.log').read_bytes(),self.source['logs']['stdout'])
        for name,raw in self.source['originals'].items():self.assertEqual((root/'provenance'/name).read_bytes(),raw)
        for step in ('claim','prepare'):
            raw=capture.checkpoint.strict_json((root/'provenance'/(step+'-receipt.json')).read_bytes())
            self.assertEqual(raw['status'],'committed')
        manifest=capture.checkpoint.load_snapshot(root/'provenance/checkpoint',result['checkpoint_manifest_sha256'])
        self.assertIn('src/base.txt',manifest['files']);self.assertIn('expense_summary.py',manifest['files'])
        self.assertEqual(result['artifact_sha256'],request['artifact_sha256'])
        observation=dict(format='native-checker-capture/1',spec=self.bridge.spec,attempt=request,result=result)
        capture.validate_observation(observation)
        configured=dict(observation,attempt=None,result=None);attempted=dict(observation,result=None)
        capture.validate_transition(None,configured);capture.validate_transition(configured,attempted)
        capture.validate_transition(attempted,observation);capture.validate_transition(observation,observation)
        for previous,current in ((configured,None),(attempted,configured),(observation,attempted),
                                 (observation,dict(observation,spec=dict(self.bridge.spec,export_root=str(self.exports/'replacement'))))):
            with self.assertRaises(ValueError):capture.validate_transition(previous,current)
        for changed in (dict(observation,format='other'),dict(observation,spec=dict(self.bridge.spec,oracle_sha256='0'*64)),
                        dict(observation,attempt=dict(request,spec_sha256='0'*64)),
                        dict(observation,result=dict(result,writer_stop_confirmed=True))):
            with self.subTest(changed=changed['format']),self.assertRaises(ValueError):capture.validate_observation(changed)

    def test_actual_shape_restores_capture_and_rejects_changed_original_operations(self):
        executor,record=self.finished();request,result=self.save(executor,record)
        flow=dict(self.flow,binding={'bootstrap_id':'capture-fixture'})
        ops=[dict(step=step,request={'operation_id':'console:capture-fixture:native:'+step},observed=True,receipt_sha256='a'*64)
             for step in ('claim','prepare','launch')]
        # Explicit shape-only fixture; the integration above verifies actual
        # Store receipts. Do not label these synthetic shape rows Store proof.
        request=dict(request,launch_operations_sha256=fingerprint(ops))
        value=dict(format='console-native-execution/1',handle=flow['handle'],wp_id='WP-A',
            registration_sha256='b'*64,authorization_sha256='c'*64,
            config={'worker_id':'worker-a','session_id':'session-a','actor':'principal-a','launcher_binding':'d'*64,'lease_seconds':600},
            operations=ops,observation=dict(format='native-checker-capture/1',spec=self.bridge.spec,attempt=request,result=result))
        restored=ConsoleNativeExecution(root=self.root,flow_inputs=lambda:flow,flow_status=Mock(),original=value,preserve=Mock())
        self.assertEqual(restored.inputs,value)
        for mutation in ('operation','spec','unsafe_result'):
            changed=copy.deepcopy(value)
            if mutation=='operation':changed['operations'][0]['receipt_sha256']='f'*64
            elif mutation=='spec':changed['observation']['spec']['export_root']=str(self.exports/'changed')
            else:changed['observation']['result']['submitted']=True
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                ConsoleNativeExecution(root=self.root,flow_inputs=lambda:flow,flow_status=Mock(),original=changed,preserve=Mock())

    def test_complete_replay_after_expiry_has_no_store_or_preserve_effect(self):
        executor,record=self.finished();request,result=self.save(executor,record)
        before=self.store.path.read_bytes()
        with patch('framework.lite.native_capture.preserve_invocation',side_effect=AssertionError('no repeat')), \
             patch('framework.local.store.now',return_value='2099-01-01T00:00:00Z'):
            self.assertEqual(self.bridge.replay(request=request,result=result),result)
        self.assertEqual(before,self.store.path.read_bytes())

    def test_capture_itself_is_preservation_not_new_execution_after_expiry(self):
        executor,record=self.finished()
        with patch('framework.local.store.now',return_value='2099-01-01T00:00:00Z'), \
             patch('framework.local.handoff.now',return_value='2099-01-01T00:00:00Z'), \
             patch('framework.adapters.store_binding.now',return_value='2099-01-01T00:00:00Z'):
            request,result=self.save(executor,record)
        self.assertTrue(result['provisional']);self.assertFalse(result['recovery_authorized'])
        self.assertEqual(request['invocation_id'],record['invocation_id'])

    def test_second_sources_drift_refused_before_preserve(self):
        executor,record=self.finished();request=self.request(executor,record)
        original=copy.deepcopy(self.source);changed=copy.deepcopy(original)
        changed['logs']['stdout']=b'drift between preview and retained source'
        with patch.object(self.bridge,'_sources',side_effect=[original,changed]),patch('framework.lite.native_capture.preserve_invocation') as preserve:
            with self.assertRaises(ValueError):self.save(executor,record,request)
            preserve.assert_not_called()
        self.assertTrue(list(self.exports.glob('capture-*/intent.json')))

    def test_domain_or_original_reservation_drift_refused(self):
        executor,record=self.finished();request=self.request(executor,record)
        for group,key in [('domain_raw','removed'),('originals','launches.json')]:
            changed=copy.deepcopy(self.source);changed[group][key]+=b'changed'
            with self.subTest(group=group),self.assertRaises(ValueError):self.bridge._bind_source(request,changed)

    def test_fixed_artifact_limit_accepts_65536_rejects_65537(self):
        executor,record=self.finished();path=executor.cwd/'expense_summary.py'
        path.write_bytes(b'#'*65536);self.request(executor,record)
        path.write_bytes(b'#'*65537)
        with self.assertRaises(ValueError):self.request(executor,record)

    def test_artifact_symlink_is_not_followed(self):
        executor,record=self.finished();path=executor.cwd/'expense_summary.py'
        path.unlink();path.symlink_to(executor.cwd/'src/base.txt')
        with self.assertRaises((ValueError,OSError)):self.request(executor,record)

    def test_partial_and_missing_raw_records_never_become_complete(self):
        executor,record=self.finished();self.source_patch.stop()
        for mutation in ({'native_partial_capture':{'complete':False}}, {'stdout_sha256':None}, {'exit_code':2}, {'state':'outcome_unknown'}):
            invalid=copy.deepcopy(record);invalid.update(mutation)
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):self.bridge._sources(executor,invalid)

    def test_raw_hash_mismatch_refused_before_native_config(self):
        executor,record=self.finished();self.source_patch.stop()
        (executor.root/(record['invocation_id']+'.stdout')).write_bytes(b'changed')
        with self.assertRaises(ValueError):self.bridge._sources(executor,record)

    def test_real_source_reader_original_files_and_domain_chain(self):
        executor,record=self.finished();self.source_patch.stop();m=capture.native_cgroup
        protected=self.exports.parent/(self.exports.name+'-domain-fixture');protected.mkdir(mode=0o700)
        self.addCleanup(lambda:__import__('shutil').rmtree(protected))
        domain=protected/'domain';domain.mkdir(mode=0o700)
        config=protected/'launch.json';config.write_bytes(b'SYNTHETIC original configuration')
        review=protected/'launch-review.json';review.write_bytes(b'SYNTHETIC original launch review')
        registration=dict(format='native-cgroup-registration/1',invocation_id=record['invocation_id'],
            binding_sha256=executor.binding,intent_sha256=record['intent_sha256'],review_sha256=capture.digest(review.read_bytes()),
            authority=record['authority'],parent_identity={'device':2,'inode':3},workspace=str(executor.cwd),
            prompt_sha256=m.PROMPT_SHA,expires_at=self.state()['snapshot']['authorizations'][0]['expires_at'])
        domain_fixture.NativeCgroupTests.receipts(SimpleNamespace(root=domain,registration=registration,pin=capture.digest(m.canonical(registration))))
        self.bridge.domain_root=domain
        # Only original fixed launcher linkage is a synthetic substitute here;
        # reader, descriptor/log hashes and twelve-record observer are real.
        with patch.object(m,'CONFIG',config),patch.object(m,'REVIEW',review), \
             patch.object(m,'original_registration',return_value=registration) as original:
            actual=self.bridge._sources(executor,record)
            self.assertEqual(actual['descriptor'],self.source['descriptor'])
            self.assertEqual(actual['originals']['launches.json'],(Path(executor.launch_domain)/'launches.json').read_bytes())
            self.assertEqual(actual['originals']['invocation-record.json'],(executor.root/(record['invocation_id']+'.json')).read_bytes())
            self.assertEqual(set(actual['domain_raw']),set(capture.DOMAIN_NAMES))
            self.assertFalse(capture.checkpoint.strict_json(actual['observation'])['writer_stop_confirmed'])
            original.assert_called_once()
            (domain/'removed.json').unlink()
            with self.assertRaises(FileNotFoundError):self.bridge._sources(executor,record)

    def test_wrong_oracle_review_and_overlapping_roots_refused(self):
        args=dict(project_root=self.root,export_root=self.exports,oracle_bytes=ORACLE.read_bytes(),
            checker_domain_review_bytes=b'review',checker_domain_review_sha256=capture.digest(b'review'))
        for change in ({'oracle_bytes':b'wrong'},{'checker_domain_review_sha256':'0'*64},{'export_root':self.root}):
            with self.subTest(change=change),self.assertRaises(ValueError):capture.NativeCaptureBridge(**dict(args,**change))

    def test_export_cannot_nest_original_invocation_control(self):
        executor,record=self.finished();self.source_patch.stop()
        self.bridge.export_root=executor.root
        with self.assertRaises(ValueError):self.bridge._sources(executor,record)

    def test_changed_export_refuses_replay_without_store_write(self):
        executor,record=self.finished();request,result=self.save(executor,record);before=self.store.path.read_bytes()
        path=self.exports/result['relative_path']/'inputs/subject/expense_summary.py';path.write_bytes(b'changed')
        with self.assertRaises(ValueError):self.bridge.replay(request=request,result=result)
        self.assertEqual(before,self.store.path.read_bytes())

    def test_interrupted_export_not_adopted_and_original_checkpoint_retained(self):
        executor,record=self.finished();request=self.request(executor,record);original=capture.write_new
        def fail(path,raw,**kwargs):
            if path.name=='expense-check.json':raise OSError('synthetic interruption')
            return original(path,raw,**kwargs)
        with patch.object(capture,'write_new',side_effect=fail),self.assertRaises(OSError):self.save(executor,record,request)
        self.assertEqual(len(self.state()['snapshot']['checkpoints']),1)
        before=self.store.path.read_bytes()
        with self.assertRaises(FileExistsError):self.save(executor,record,request)
        self.assertEqual(before,self.store.path.read_bytes())

    def test_empty_or_path_operation_ids_rejected(self):
        executor,record=self.finished()
        for value in ('','../other','x'*161):
            with self.subTest(value=value),self.assertRaises(ValueError):
                self.bridge.preview(executor,record,operation_id=value,preservation_operation_id='preserve',flow=self.flow,operations=self.operations)


class CaptureJournalTests(unittest.TestCase):
    """No process fixture: explicit fake exporter tests original ordering only."""
    def setUp(self):
        self.flow=dict(handle='original',binding={'bootstrap_id':'fixed'},registration={'original':'registration'},authorization={'original':'authorization'})
        self.saved=[]
        self.value=dict(format='console-native-execution/1',handle='original',wp_id='WP-1',
            registration_sha256=fingerprint(self.flow['registration']),authorization_sha256=fingerprint(self.flow['authorization']),
            config={'worker_id':'worker','session_id':'session','actor':'actor','launcher_binding':'a'*64,'lease_seconds':600},
            operations=[],observation={'format':'native-checker-capture/1','spec':{},'attempt':None,'result':None})
        for step in ('claim','prepare','launch'):
            self.value['operations'].append(dict(step=step,request={'operation_id':'console:fixed:native:'+step},observed=True,receipt_sha256='b'*64))
        self.controller=object.__new__(ConsoleNativeExecution)
        self.controller.inputs=copy.deepcopy(self.value);self.controller._blocked=False
        self.controller._flow_inputs=lambda:copy.deepcopy(self.flow)
        self.controller._flow_status=lambda p:{'registration':{'status':'committed'},'authorization':{'receipt_status':'committed'}}
        self.controller.store=Mock();self.controller.store.inspect.return_value={'state':{}}
        self.controller._preserve=lambda value:self.saved.append(copy.deepcopy(value)) or True
        self.controller._shape=Mock()  # Shape is tested separately using actual observations.
        self.controller._record=Mock(return_value=(object(),{'original':'record'}))
        self.bridge=Mock();self.bridge.binding=fingerprint({});self.controller.capture_bridge=self.bridge
        self.request={'operation_id':'console:fixed:native:capture','flow_sha256':fingerprint(self.flow)};self.result={'original':'completed'}
        self.bridge.preview.return_value=self.request
        self.bridge.replay.return_value=self.result
        def materialize(*args,**kwargs):
            self.assertEqual(self.saved[-1]['observation']['attempt'],self.request)
            self.assertIsNone(self.saved[-1]['observation']['result'])
            return self.result
        self.bridge.materialize.side_effect=materialize

    def test_attempt_precedes_effect_and_result_preserves_original_three_ops(self):
        self.assertEqual(self.controller.capture_inputs({'handle':'original','confirm':True}),self.result)
        self.assertEqual(len(self.saved),2);self.assertEqual(self.saved[-1]['operations'],self.value['operations'])

    def test_unknown_attempt_restore_never_materializes_or_changes_id(self):
        self.controller.inputs['observation']['attempt']=self.request
        with self.assertRaises(ValueError):self.controller.capture_inputs({'handle':'original','confirm':True})
        self.bridge.materialize.assert_not_called();self.controller._record.assert_not_called();self.assertEqual(self.saved,[])

    def test_failed_export_keeps_original_pending_attempt(self):
        self.bridge.materialize.side_effect=OSError('synthetic response loss')
        with self.assertRaises(OSError):self.controller.capture_inputs({'handle':'original','confirm':True})
        self.assertTrue(self.controller._blocked);self.assertEqual(len(self.saved),1)
        self.assertEqual(self.saved[0]['observation']['attempt'],self.request)
        with self.assertRaises(ValueError):self.controller.capture_inputs({'handle':'original','confirm':True})
        self.assertEqual(self.bridge.materialize.call_count,1)

    def test_completed_replay_needs_no_live_launcher_or_grant(self):
        self.controller.inputs['observation'].update(attempt=self.request,result=self.result)
        self.controller._flow_status=Mock(side_effect=AssertionError('no renewed grant lookup'))
        self.assertEqual(self.controller.capture_inputs({'handle':'original','confirm':True}),self.result)
        self.bridge.materialize.assert_not_called();self.controller._record.assert_not_called();self.assertEqual(self.saved,[])

    def test_browser_extra_fields_or_false_confirmation_refused(self):
        for payload in ({'handle':'other','confirm':True},{'handle':'original','confirm':False},
                        {'handle':'original','confirm':True,'path':'/tmp/forged'}):
            with self.subTest(payload=payload),self.assertRaises(ValueError):self.controller.capture_inputs(payload)
        self.bridge.preview.assert_not_called();self.assertEqual(self.saved,[])

    def test_attempt_persist_failure_never_calls_materialize(self):
        self.controller._preserve=Mock(side_effect=OSError('journal fsync failed'))
        with self.assertRaises(OSError):self.controller.capture_inputs({'handle':'original','confirm':True})
        self.bridge.materialize.assert_not_called();self.assertTrue(self.controller._blocked)

    def test_final_result_persist_failure_cannot_replay_unconfirmed_memory(self):
        def persist(value):
            if value['observation']['result'] is not None:raise OSError('final result journal unavailable')
            self.saved.append(copy.deepcopy(value));return True
        self.controller._preserve=persist
        with self.assertRaises(OSError):self.controller.capture_inputs({'handle':'original','confirm':True})
        self.assertTrue(self.controller._blocked)
        with self.assertRaises(ValueError):self.controller.capture_inputs({'handle':'original','confirm':True})
        self.bridge.replay.assert_not_called();self.assertIsNone(self.saved[0]['observation']['result'])

    def test_trusted_app_delegates_no_public_handle_or_checker(self):
        app=object.__new__(NativeConsoleApp);app._controller=Mock();bridge=object()
        app.configure_capture(bridge=bridge);app.capture_inputs(handle='original',confirm=True)
        app._controller.configure_native_capture.assert_called_once_with(bridge=bridge)
        app._controller.capture_native_inputs.assert_called_once_with({'handle':'original','confirm':True})
        app._controller.handle.assert_not_called()

    def test_collect_still_refuses_even_if_capture_completed(self):
        self.controller.inputs['observation'].update(attempt=self.request,result=self.result)
        with self.assertRaises(ValueError):self.controller.collect({'handle':'original','confirm':True})
        self.assertEqual(self.saved,[])


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires exact admitted isolation; NOT_RUN')
class BootstrapCaptureHistoryTests(unittest.TestCase):
    setUp=bootstrap_fixture.ConsoleBootstrapTests.setUp
    bootstrap=bootstrap_fixture.ConsoleBootstrapTests.bootstrap

    def test_valid_hash_tail_cannot_erase_native_capture_on_fresh_false_restore(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        bridge=capture.NativeCaptureBridge(project_root=self.root,export_root=Path(temp.name).resolve(),
            oracle_bytes=ORACLE.read_bytes(),checker_domain_review_bytes=b'SYNTHETIC NOT admission',
            checker_domain_review_sha256=capture.digest(b'SYNTHETIC NOT admission'))
        controller=self.bootstrap(fresh=True,task_profile=PROFILE,allowed_paths=list(PATHS))
        # Explicit fixture injection through the existing original-chain writer.
        # No worker is configured/launched, and no capture attempt is executed.
        execution=dict(format='console-native-execution/1',handle=None,wp_id=None,
            registration_sha256='a'*64,authorization_sha256='b'*64,
            config=dict(worker_id='fixed-worker',session_id='fixed-session',actor='fixture-owner',launcher_binding='c'*64,lease_seconds=600),
            operations=[],observation=dict(format='native-checker-capture/1',spec=bridge.spec,attempt=None,result=None))
        controller._preserve_execution(execution);controller.close()
        restored=self.bootstrap(fresh=False,task_profile=PROFILE,allowed_paths=list(PATHS));restored.close()
        head=json.loads((self.artifacts/'head.json').read_bytes())
        previous=json.loads((self.artifacts/('request-%08d.json'%head['sequence'])).read_bytes())
        previous['inputs']['execution']['observation']=None
        tail=dict(format='console-input-version/1',sequence=head['sequence']+1,
            previous_sha256=head['sha256'],inputs=previous['inputs'])
        raw=canonical(tail)
        capture.write_new(self.artifacts/('request-%08d.json'%tail['sequence']),raw)
        atomic_json(self.artifacts/'head.json',dict(format='console-input-head/1',sequence=tail['sequence'],sha256=capture.digest(raw)))
        before={p.name:p.read_bytes() for p in self.artifacts.iterdir()}
        with self.assertRaises(ValueError):self.bootstrap(fresh=False,task_profile=PROFILE,allowed_paths=list(PATHS))
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.artifacts.iterdir()})
