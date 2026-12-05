"""Independent A01-only probes and real Store -> export -> capsule fixtures."""
import base64
import subprocess
import sys
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from framework.lite.quality_handoff import prepare_quality_plan
from framework.local.storage import atomic_json
from scripts import v4_lite as cli_module
from framework.quality import collector as contract
from scripts.run_worker_demo import make_quality_subject
import test_lite_delivery as export_fixture

TRUSTED=Path(os.environ['V4_INDEPENDENT_TRUSTED'])
COLLECTOR_PIN='f4ad7874c7dc9415f4dc0d1d26f2d4d095b42ef7580b786152f0886452d9ab6f'
EXPECTED=b'Independent expected document output.\n'

def write(path,value):path.write_bytes(contract.canonical(value)+b'\n')

def fixture(root,content=EXPECTED,extracted=None):
    root.mkdir(exist_ok=True)
    trusted=root/'quality';trusted.mkdir();scratch=root/'scratch';scratch.mkdir()
    if extracted is None:
        binding=dict(format='worker-delivery-binding/1',wp_id='WP-DOC-INDEPENDENT',wp_revision=7,
            assignment_id='independent-assignment',worker_id='independent-worker',workspace_id='independent-workspace',
            epoch=2,token=3,path='docs/acceptance.md',artifact_sha256=contract.digest(content),baseline_sha='a'*40,
            authority_sha256='b'*64,submit_operation_id='original-submit',submit_revision=11,
            provenance='synthetic_fixture',scope='document-artifact')
        extracted=dict(delivery_bytes=content,binding=binding)
    capsule=make_quality_subject(trusted,root/'git-capsule',extracted)
    program=(TRUSTED/'source/framework/quality/collector.py').read_bytes()
    assert contract.digest(program)==COLLECTOR_PIN
    (trusted/'collector.py').write_bytes(program)
    oracle=contract.strict_json((TRUSTED/'independent-oracle.json').read_bytes())
    # Only fixture identity follows original export; expected bytes are fixed
    # independently by the host before A01 and never derived from delivery.
    oracle.update(wp_id=extracted['binding']['wp_id'],wp_revision=extracted['binding']['wp_revision'])
    reviewed=dict(binding_sha256=contract.digest((trusted/'subject/delivery-binding.json').read_bytes()),
        capsule_sha256=contract.digest(contract.canonical(capsule)),oracle_sha256=contract.digest(contract.canonical(oracle)),
        collector_sha256=COLLECTOR_PIN)
    return dict(trusted_root=str(trusted),scratch_root=str(scratch),run_id='independent-'+root.name,
        capsule=capsule,oracle=oracle,reviewed=reviewed,python_version='3.9.6')

def invoke(case,action,payload,folder,index):
    folder.mkdir(exist_ok=True);path=folder/('request-'+str(index)+'.json');write(path,payload);raw=path.read_bytes()
    argv=[sys.executable,'-B','-S',str(TRUSTED/'source/scripts/v4_lite.py'),action,'--root',str(case.root),'--input',str(path)]
    result=subprocess.run(argv,capture_output=True,text=True,timeout=20)
    assert path.read_bytes()==raw
    observed=dict(argv=argv,request_sha256=contract.digest(raw),request_filename=path.name,
        exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr)
    write(folder/('interaction-'+str(index)+'.json'),observed)
    return result


def actual_setup(content,output):
    case=export_fixture.DeliveryTests('test_complete_journey_and_cli_export_without_acceptance_or_authority_write')
    with patch.object(export_fixture,'CONTENT',content):case.setUp()
    output.mkdir(exist_ok=True)
    result=invoke(case,'export-delivery',case.export_request,output/'cli',0)
    assert result.returncode==0,result.stderr
    exported=contract.strict_json(result.stdout);assert exported['engineering_accepted'] is False and exported['authority_written'] is False
    capture=dict(binding=exported['binding'],authority_sha256=exported['authority_sha256'],delivery_bytes=base64.b64decode(exported['content_base64'],validate=True))
    assert capture['delivery_bytes']==content
    args=fixture(output,content,capture)
    request=dict(format='lite-quality-request/1',delivery=case.export_request,quality=args)
    return case,capture,args,request


class IndependentQualityCliTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name).resolve()
        self.case,self.capture,self.args,self.request=actual_setup(EXPECTED,self.root)
        self.addCleanup(self.case.doCleanups);self.counter=1
    def call(self,request=None,expected=0):
        result=invoke(self.case,'prepare-quality',request or self.request,self.root/'cli',self.counter);self.counter+=1
        self.assertEqual(result.returncode,expected,result.stderr)
        if expected:self.assertEqual(result.stdout,'')
        return result
    def emit(self,**facts):print(json.dumps({'independent_quality_cli_probe':self._testMethodName,**facts}),flush=True)

    def test_repeat_cli_preserves_original_request_refs_and_authority(self):
        before=self.case.state_path.read_bytes();first=self.call();second=self.call()
        self.assertEqual(first.stdout,second.stdout);self.assertEqual(before,self.case.state_path.read_bytes())
        saved=contract.strict_json((self.root/'cli/request-1.json').read_bytes())
        self.assertEqual(saved['delivery'],self.case.export_request)
        self.assertEqual([saved['delivery'][k]['operation_id'] for k in ['registration','authorization','submission']],['registered','authorized','submit'])
        self.assertFalse(self.case.state()['operations']['submit']['result']['accepted'])
        self.emit(successful_cli_prepares=2,request_refs_preserved=True,authority_writes=0,engineering_accepted=False)

    def test_post_export_authority_revision_change_rejects_old_capsule(self):
        state=self.case.state();state['revision']+=1;atomic_json(self.case.state_path,state);before=self.case.state_path.read_bytes()
        result=self.call(expected=2);self.assertIn('capsule differs',result.stderr);self.assertEqual(before,self.case.state_path.read_bytes())
        self.emit(stale_authority_snapshot_rejected=True,existing_changed_authority_preserved=True)

    def test_expired_grant_at_observed_read_cannot_prepare(self):
        import framework.lite.delivery as delivery
        before=self.case.state_path.read_bytes();expiry=self.case.export_request['authorization']['payload']['expires_at']
        with patch.object(delivery,'now',return_value=expiry),self.assertRaisesRegex(ValueError,'expired'):
            cli_module.prepare_quality(self.case.root,self.request)
        self.assertEqual(before,self.case.state_path.read_bytes())
        self.emit(expired_grant_rejected=True,method='A01 API clock boundary, no host/global clock change',authority_writes=0)

    def test_authority_change_after_first_helper_is_rejected_and_preserved(self):
        real=cli_module.prepare_quality_plan;calls=[]
        def changed(**args):
            plan=real(**args);calls.append(True)
            if len(calls)==1:
                state=self.case.state();state['snapshot']['project']['paused']=True;atomic_json(self.case.state_path,state)
            return plan
        with patch.object(cli_module,'prepare_quality_plan',side_effect=changed),self.assertRaises(ValueError):
            cli_module.prepare_quality(self.case.root,self.request)
        self.assertEqual(len(calls),1);self.assertTrue(self.case.state()['snapshot']['project']['paused'])
        self.emit(changed_during_preparation_rejected=True,foreign_change_preserved=True,helper_calls=1)

    def test_api_does_not_spawn_collector_or_write_files(self):
        before=self.case.state_path.read_bytes();files={str(p):p.read_bytes() for p in (self.root/'quality').rglob('*') if p.is_file()}
        with patch.object(contract.subprocess,'Popen',side_effect=AssertionError('prepare cannot execute')) as spawn:
            result=cli_module.prepare_quality(self.case.root,self.request);self.assertEqual(spawn.call_count,0)
        self.assertEqual(before,self.case.state_path.read_bytes());self.assertEqual(files,{str(p):p.read_bytes() for p in (self.root/'quality').rglob('*') if p.is_file()})
        self.assertEqual(result['format'],'quality-plan/1');self.assertNotIn('accepted',result)
        self.emit(spawn_calls=0,quality_files_changed=False,authority_writes=0,acceptance_created=False)

    def test_linked_or_nonfinite_cli_input_has_no_successful_output(self):
        path=self.root/'bad-input.json';write(path,self.request);alias=self.root/'alias.json';os.link(path,alias)
        argv=[sys.executable,'-B','-S',str(TRUSTED/'source/scripts/v4_lite.py'),'prepare-quality','--root',str(self.case.root),'--input',str(path)]
        result=subprocess.run(argv,capture_output=True,text=True,timeout=20);self.assertEqual(result.returncode,2);self.assertEqual(result.stdout,'')
        alias.unlink();path.write_text('{"value":NaN}');result=subprocess.run(argv,capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,2);self.assertEqual(result.stdout,'');self.assertIn('nonfinite',result.stderr)
        self.emit(linked_input_rejected=True,nonfinite_input_rejected=True)


def generate_collector_inputs(root):
    root.mkdir()
    for name,content in [('positive',EXPECTED),('negative',b'Altered delivery does not satisfy independent oracle.\n')]:
        case=None;base=root/name
        try:
            case,captured,args,request=actual_setup(content,base)
            before=case.state_path.read_bytes();prepared=invoke(case,'prepare-quality',request,base/'cli',1)
            assert prepared.returncode==0,prepared.stderr
            plan=contract.strict_json(prepared.stdout);assert plan['format']=='quality-plan/1'
            (base/'quality/plan.json').write_text(prepared.stdout)
            write(base/'helper-input.json',args);write(base/'quality-request.json',request);write(base/'export-request.json',case.export_request)
            write(base/'captured-export.json',dict(binding=captured['binding'],authority_sha256=captured['authority_sha256'],content_hex=captured['delivery_bytes'].hex()))
            (base/'authority-before.json').write_bytes(before);(base/'authority-after.json').write_bytes(case.state_path.read_bytes())
            write(base/'child.json',case.child_evidence)
            assert before==case.state_path.read_bytes() and not case.state()['operations']['submit']['result']['accepted']
            assert plan['wp_id']!='WP-B'
            write(base/'chain.json',dict(actual_store_registration_authorization_claim_prepare=True,
                fixed_child_exit=case.child_evidence['exit_code'],actual_submit_release=True,actual_export_cli=True,
                actual_git_capsule=True,actual_prepare_quality_cli=True,original_requests_preserved=True,
                authority_bytes_unchanged=True,engineering_accepted=False,expected_oracle_sha256=contract.digest(EXPECTED),
                artifact_sha256=contract.digest(content),run_id=plan['run_id'],wp_id=plan['wp_id'],wp_revision=plan['wp_revision']))
            print(json.dumps({'independent_quality_cli_chain':name,'wp_id':plan['wp_id'],'wp_revision':plan['wp_revision'],
                'export_cli_exit':0,'prepare_cli_exit':prepared.returncode,'authority_unchanged':True,'engineering_accepted':False}),flush=True)
        finally:
            if case is not None:case.doCleanups()
