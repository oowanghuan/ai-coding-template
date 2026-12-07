"""Prepared NOT_RUN orchestration checks; all subprocess/Docker results fake.

Import only in a future independently reviewed isolated suite. These tests are
not real canaries, permission proof, external approval, or recorder admission.
"""
import base64
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).with_name('control.py')


@unittest.skipUnless(os.environ.get('V4_TEST_RECORDER_ORCHESTRATION')=='1','SOURCE prepared; exact isolated domain required')
class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('synthetic_orchestration',SOURCE)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        root=Path(temp.name).resolve();m=self.m
        m.DOMAIN=root/'domain';m.DOMAIN.mkdir();m.PRODUCT=root/'product';m.PRODUCT.mkdir()
        m.T=m.PRODUCT/'T';m.T.mkdir();m.CONTROL=m.DOMAIN/'control.py';m.CONFIG=m.DOMAIN/'control-input.json'
        m.JOURNAL=m.DOMAIN/'operation.json';m.LOGS=m.DOMAIN/'control-logs';m.LOGS.mkdir()
        self.clock=[datetime(2026,12,7,tzinfo=timezone.utc).timestamp()]
        m.time=SimpleNamespace(time=lambda:self.clock[0],monotonic=lambda:self.clock[0])
        def forbidden(*args,**kwargs):raise AssertionError('real subprocess forbidden')
        m.subprocess=SimpleNamespace(Popen=forbidden,PIPE=-1,DEVNULL=-3,TimeoutExpired=__import__('subprocess').TimeoutExpired)
        self.journal=dict(format='linux-document-orchestration/1',operation_id=m.OPERATION,configuration_sha256='a'*64,
            run_id=m.RUN_ID,case_id=m.CASE_ID,phases={},calls=[],unknown=False)
        self.cfg=dict(run_id=m.RUN_ID,case_id=m.CASE_ID,controller_sha256='e'*64,bootstrap_manifest_sha256=None)

    def stage(self,phase):
        path=self.m.DOMAIN/'stages'/phase;path.mkdir(parents=True)
        raw=self.m.canonical(dict(phase=phase,run_id=self.m.RUN_ID,logical_base=str(self.m.PRODUCT)))
        (path/'stage-manifest.json').write_bytes(raw);pin=self.m.sha(raw)
        artifacts={name:dict(sha256=self.m.sha(b'fixed synthetic bytes\n'),size=22,
            base64=base64.b64encode(b'fixed synthetic bytes\n').decode()) for name in self.m.OUTPUTS[phase]}
        routing=([dict(original=str(self.m.T/name),actual='/output/collection/'+name)
            for name in ('aggregation-intent.json','evidence.json')] if phase=='aggregate' else [])
        return pin,dict(format='linux-quality-postprocess/1',phase=phase,state='complete',manifest_sha256=pin,
            input_hashes_unchanged=True,outer_cleanup_confirmed=True,execution_admitted=False,
            artifacts=artifacts,collector_write_routing=routing)

    def helper(self,phase,pin,result):
        with patch.object(self.m,'call',return_value=(0,self.m.canonical(result),b'')):
            return self.m.publish_helper(self.journal,phase,pin,None)

    def prepared(self):
        now=self.clock[0]
        value=dict(run_id=self.m.RUN_ID,case_id=self.m.CASE_ID,recorder_sha256=self.m.RECORDER_SHA,
            controller_sha256=self.cfg['controller_sha256'],created_at=datetime.fromtimestamp(now-1,timezone.utc).isoformat(),
            expires_at=datetime.fromtimestamp(now+599,timezone.utc).isoformat())
        raw=self.m.canonical(value);(self.m.T/'preparation.json').write_bytes(raw)
        self.journal['phases']['prepare']=dict(input_sha256=self.m.sha(raw),expires_at=value['expires_at'])
        return value

    def retirement_fixture(self):
        m=self.m;directory=m.T/'preparation';directory.mkdir();seed='b'*64;image='c'*64
        op=dict(state='complete',pending_effect=None,operation_id=m.RUN_ID+':image',run_id=m.RUN_ID,case_id=m.CASE_ID,
            seed_id=seed,image_sha256=image,nonce='d'*32,image_payload_sha256='e'*64,registration_sha256='f'*64)
        original=dict(Id='sha256:'+image,Config=dict(Labels={'v4.nonce':op['nonce']}),RootFS=dict(Layers=['known']))
        raw=m.canonical(op);(directory/'operation.json').write_bytes(raw)
        iraw=m.canonical([original]);(directory/'derived-image.json').write_bytes(iraw)
        manifest=dict(image_sha256=image,records={'operation.json':m.sha(raw),'derived-image.json':m.sha(iraw)})
        raw=m.canonical(manifest);(directory/'manifest.json').write_bytes(raw)
        observed=dict(Id=seed,Image=m.BASE_IMAGE,Name='/v4-linux-document-input-'+op['registration_sha256'][:24],
            Config=dict(Labels={'v4.operation':op['operation_id'],'v4.nonce':op['nonce'],'v4.payload':op['image_payload_sha256']}),
            State=dict(Status='created',Running=False,Pid=0,StartedAt='0001-01-01T00:00:00Z'))
        return m.sha(raw),op,original,observed

    def test_exact_hex_pin_is_accepted_without_escaped_anchor_regression(self):
        self.assertEqual(self.m.pin('a'*64),'a'*64)
        for value in ('a'*63,'A'*64,'a'*64+'\n','a'*64+'\\Z',None):
            with self.subTest(value=value),self.assertRaises(ValueError):self.m.pin(value)

    def test_bootstrap_fixed_output_publication_keeps_original_files(self):
        pin,result=self.stage('bootstrap');(self.m.T/'original.json').write_bytes(b'original')
        before=self.m.snapshot();receipt=self.helper('bootstrap',pin,result)
        after=self.m.snapshot();self.assertTrue(all(after[k]==v for k,v in before.items()))
        self.assertEqual(set(receipt['output_sha256']),self.m.OUTPUTS['bootstrap'])
        self.assertEqual((self.m.T/'subject/check.py').read_bytes(),b'fixed synthetic bytes\n')

    def test_helper_unknown_cleanup_wrong_pin_and_extra_artifact_do_not_publish(self):
        pin,result=self.stage('handoff')
        variants=[dict(result,state='unknown'),dict(result,outer_cleanup_confirmed=False),
            dict(result,manifest_sha256='0'*64),dict(result,phase='gate'),
            dict(result,artifacts=dict(result['artifacts'],unexpected={'sha256':'0'*64,'size':0,'base64':''}))]
        for value in variants:
            with self.assertRaises(ValueError):self.helper('handoff',pin,value)
            self.assertEqual(self.m.snapshot(),{})

    def test_all_artifact_hashes_prevalidated_before_any_publication(self):
        pin,result=self.stage('bootstrap');last=next(reversed(result['artifacts']))
        result['artifacts'][last]['sha256']='0'*64
        with self.assertRaises(ValueError):self.helper('bootstrap',pin,result)
        self.assertEqual(self.m.snapshot(),{})

    def test_existing_original_artifact_never_overwritten(self):
        pin,result=self.stage('handoff');(self.m.T/'plan.json').write_bytes(b'original')
        with self.assertRaises(ValueError):self.helper('handoff',pin,result)
        self.assertEqual((self.m.T/'plan.json').read_bytes(),b'original')

    def test_only_exact_two_collector_write_routes_are_accepted(self):
        pin,result=self.stage('aggregate');bad=dict(result,collector_write_routing=[])
        with self.assertRaises(ValueError):self.helper('aggregate',pin,bad)
        self.assertEqual(self.m.snapshot(),{})
        receipt=self.helper('aggregate',pin,result)
        self.assertEqual(receipt['collector_write_routing'],result['collector_write_routing'])

    def test_original_preparation_expiry_cannot_be_renewed_by_record_registration(self):
        original=self.prepared();final=dict(original,expires_at=datetime.fromtimestamp(self.clock[0]+900,timezone.utc).isoformat())
        raw=self.m.canonical(final);(self.m.T/'final-registration.json').write_bytes(raw)
        with self.assertRaises(ValueError):self.m.window(self.cfg,self.journal,'record',self.m.sha(raw))
        self.clock[0]+=600
        with self.assertRaises(ValueError):self.m.window(self.cfg,self.journal,'handoff','b'*64)
        # Intent persistence consumes the original window; do not start a late child.
        absolute=self.clock[0]+1;save=self.m.save
        def slow_save(value):
            save(value);self.clock[0]+=2
        with patch.object(self.m,'save',slow_save),patch.object(self.m.subprocess,'Popen') as launch:
            with self.assertRaises(ValueError):
                self.m.call(self.journal,'record',['fixed-owned-mock'],timeout=30,absolute=absolute)
            launch.assert_not_called()
        self.assertTrue(self.journal['unknown'])

    def test_completed_snapshot_change_refuses_continuation(self):
        (self.m.T/'original.json').write_bytes(b'original')
        self.journal['phases']['bootstrap']=dict(state='complete',snapshot_after=self.m.snapshot())
        (self.m.T/'original.json').write_bytes(b'changed')
        with self.assertRaises(ValueError):self.m.preserved(self.journal)

    def test_retire_removes_only_known_original_seed_and_image_and_keeps_receipt(self):
        pin,op,image,seed=self.retirement_fixture();calls=[];removed=set();before=self.m.snapshot()
        def docker(journal,args,allowed=(0,)):
            calls.append(args)
            if args==['inspect',op['seed_id']]:
                if op['seed_id'] in removed:return 1,b'[]\n',('Error: No such object: '+op['seed_id']+'\n').encode()
                return 0,self.m.canonical([seed]),b''
            if args==['rm',op['seed_id']]:removed.add(op['seed_id']);return 0,b'',b''
            if args==['image','inspect','sha256:'+op['image_sha256']]:
                if 'image' in removed:return 1,b'[]\n',('Error: No such image: sha256:'+op['image_sha256']+'\n').encode()
                return 0,self.m.canonical([image]),b''
            if args==['image','rm','sha256:'+op['image_sha256']]:removed.add('image');return 0,b'',b''
            raise AssertionError('unexpected deletion target')
        with patch.object(self.m,'docker',docker):result=self.m.retire(self.journal,pin)
        self.assertEqual(len(calls),6);self.assertFalse(result['original_record_reclassified'])
        self.assertEqual(self.m.snapshot(),before)

    def test_retire_wrong_nonce_or_unknown_case_cid_never_deletes(self):
        pin,op,image,seed=self.retirement_fixture();seed['Config']['Labels']['v4.nonce']='0'*32
        with patch.object(self.m,'docker',return_value=(0,self.m.canonical([seed]),b'')) as call:
            with self.assertRaises(ValueError):self.m.retire(self.journal,pin)
            self.assertEqual(call.call_count,1)
        self.journal['phases']['record']=dict(state='unknown')
        (self.m.T/'record-operation.json').write_bytes(self.m.canonical(dict(cid=None)))
        with patch.object(self.m,'docker') as call:
            with self.assertRaises(ValueError):self.m.retire(self.journal,pin)
            call.assert_not_called()

    def test_unknown_original_phase_blocks_next_phase_without_subprocess(self):
        self.journal.update(unknown=True);self.m.save(self.journal)
        self.m.sys=SimpleNamespace(argv=['control.py','prepare','a'*64,'b'*64])
        with patch.object(self.m,'configuration',return_value=self.cfg),patch.object(self.m,'call') as call:
            with self.assertRaises(ValueError):self.m.main()
            call.assert_not_called()
        self.assertTrue(json.loads(self.m.JOURNAL.read_bytes())['unknown'])
        # A completed retirement is terminal even when no unknown was observed.
        self.journal.update(unknown=False,phases={'retire':{'state':'complete'}});self.m.save(self.journal)
        with patch.object(self.m,'configuration',return_value=self.cfg),patch.object(self.m,'call') as call:
            with self.assertRaises(ValueError):self.m.main()
            call.assert_not_called()

    def test_unknown_live_child_is_not_killed_or_reported_as_stopped(self):
        class Stream:
            def fileno(self):return 1
            def close(self):pass
        class Selector:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def register(self,*args):pass
            def get_map(self):return {'pending':True}
            def select(self,*args):raise TimeoutError('synthetic deadline')
        calls=[]
        process=SimpleNamespace(pid=123,stdout=Stream(),stderr=Stream(),poll=lambda:None,
            terminate=lambda:calls.append('terminate'))
        def wait(timeout):raise self.m.subprocess.TimeoutExpired('owned mock',timeout)
        process.wait=wait
        def launch(*args,**kwargs):
            saved=json.loads(self.m.JOURNAL.read_bytes());self.assertEqual(saved['calls'][0]['state'],'intent')
            return process
        with patch.object(self.m.subprocess,'Popen',launch),patch.object(self.m.selectors,'DefaultSelector',Selector):
            with self.assertRaises(ValueError):self.m.call(self.journal,'record',['fixed-owned-mock'],timeout=1,grace=1)
        row=json.loads(self.m.JOURNAL.read_bytes())['calls'][0]
        self.assertEqual(calls,['terminate']);self.assertFalse(row['child_exited'])
        self.assertEqual(row['state'],'unknown');self.assertTrue(self.journal['unknown'])
