"""Independent A01-only probes and real Store -> export -> capsule fixtures."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from framework.lite.quality_handoff import prepare_quality_plan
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

class IndependentQualityHandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.args=fixture(self.root)
    def prepare(self,**kw):return prepare_quality_plan(**dict(self.args,**kw))
    def emit(self,**facts):print(json.dumps({'independent_handoff_probe':self._testMethodName,**facts}),flush=True)
    def repin(self,args):
        args['reviewed']['oracle_sha256']=contract.digest(contract.canonical(args['oracle']))
        args['reviewed']['capsule_sha256']=contract.digest(contract.canonical(args['capsule']))

    def test_pure_helper_no_execution_no_writes_and_detached_result(self):
        before={str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        with patch.object(contract.subprocess,'Popen',side_effect=AssertionError('helper must not spawn')) as spawn:
            result=self.prepare();self.assertEqual(spawn.call_count,0)
        self.assertEqual(before,{str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
        self.args['oracle']['tests'][0]['expected_exit']=123;self.assertEqual(result['tests'][0]['expected_exit'],0)
        self.assertFalse(any(k in result for k in ['accepted','signature','authorization','gate_status']))
        self.emit(spawn_calls=0,file_writes=0,acceptance_created=False,result_detached=True)

    def test_original_oracle_pin_blocks_adaptation_to_wrong_delivered_bytes(self):
        other=self.root/'wrong';args=fixture(other,b'wrong artifact\n')
        result=prepare_quality_plan(**args)
        self.assertEqual(result['tests'][0]['expected_stdout_sha256'],contract.digest(EXPECTED))
        args['oracle']['tests'][0]['expected_stdout_sha256']=result['manifest']['artifact.txt']['sha256']
        with self.assertRaisesRegex(ValueError,'oracle'):prepare_quality_plan(**args)
        self.emit(wrong_artifact_does_not_define_oracle=True,changed_oracle_without_external_pin_rejected=True)

    def test_stale_identity_even_with_recomputed_oracle_pin_rejected(self):
        for key,value in [('wp_id','WP-STALE'),('wp_revision',8),('wp_revision',True)]:
            args=copy.deepcopy(self.args);args['oracle'][key]=value;self.repin(args)
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):prepare_quality_plan(**args)
        self.emit(stale_identity_variants_rejected=3)

    def test_forged_git_object_and_mode_do_not_pass_with_new_metadata_pin(self):
        for key in ['commit','tree','manifest_sha256']:
            args=copy.deepcopy(self.args);args['capsule']['subject'][key]='0'*len(args['capsule']['subject'][key]);self.repin(args)
            with self.subTest(key=key),self.assertRaises(ValueError):prepare_quality_plan(**args)
        path=Path(self.args['trusted_root'])/'subject/check.py';path.chmod(0o700)
        with self.assertRaises(ValueError):self.prepare()
        self.emit(rehashed_fake_git_identity_rejected=3,mode_drift_rejected=True)

    def test_empty_skipped_unknown_and_bool_exit_fail_before_plan_return(self):
        case=self.args['oracle']['tests'][0]
        variants=[[],[dict(case,required=False)],[dict(case,skip_reason='not performed')],
            [dict(case,status='unknown')],[dict(case,expected_exit=True)],[dict(case,timeout_seconds=0)]]
        for tests in variants:
            args=copy.deepcopy(self.args);args['oracle']['tests']=tests;self.repin(args)
            with self.subTest(tests=tests),self.assertRaises(ValueError):prepare_quality_plan(**args)
        self.emit(invalid_acceptance_check_variants=6,plan_returned=False)

    def test_nonfinite_and_duplicate_binding_fail_without_output_mutation(self):
        args=copy.deepcopy(self.args);args['oracle']['tests'][0]['expected_exit']=float('nan')
        with self.assertRaises(ValueError):prepare_quality_plan(**args)
        path=Path(self.args['trusted_root'])/'subject/delivery-binding.json';raw=path.read_bytes()
        malformed=b'{"wp_revision":7,'+raw[1:];path.chmod(0o600);path.write_bytes(malformed)
        args=copy.deepcopy(self.args);args['reviewed']['binding_sha256']=contract.digest(malformed)
        with self.assertRaisesRegex(ValueError,'duplicate'):prepare_quality_plan(**args)
        self.assertEqual(path.read_bytes(),malformed)
        self.emit(nonfinite_oracle_rejected=True,duplicate_binding_rejected=True,malformed_input_preserved=True)


def generate_collector_inputs(root):
    root.mkdir()
    for name,content in [('positive',EXPECTED),('negative',b'Altered delivery does not satisfy independent oracle.\n')]:
        case=export_fixture.DeliveryTests('test_complete_journey_and_cli_export_without_acceptance_or_authority_write')
        try:
            with patch.object(export_fixture,'CONTENT',content):case.setUp()
            before=case.state_path.read_bytes();captured=case.export();args=fixture(root/name,content,captured)
            assert captured['delivery_bytes']==content
            plan=prepare_quality_plan(**args)
            write(root/name/'helper-input.json',args);write(root/name/'quality/plan.json',plan)
            write(root/name/'export-request.json',case.export_request)
            write(root/name/'captured-export.json',dict(binding=captured['binding'],authority_sha256=captured['authority_sha256'],content_hex=captured['delivery_bytes'].hex()))
            (root/name/'authority-before.json').write_bytes(before)
            (root/name/'authority-after.json').write_bytes(case.state_path.read_bytes())
            write(root/name/'child.json',case.child_evidence)
            assert before==case.state_path.read_bytes()
            assert not case.state()['operations']['submit']['result']['accepted']
            assert plan['wp_id']!='WP-B'
            write(root/name/'chain.json',dict(actual_store_registration_authorization_claim_prepare=True,
                fixed_child_exit=case.child_evidence['exit_code'],actual_submit_release_export=True,
                actual_git_capsule=True,actual_helper=True,authority_bytes_unchanged=True,
                engineering_accepted=False,expected_oracle_sha256=contract.digest(EXPECTED),
                artifact_sha256=contract.digest(content),run_id=plan['run_id'],wp_id=plan['wp_id'],wp_revision=plan['wp_revision']))
            print(json.dumps({'independent_quality_chain':name,'wp_id':plan['wp_id'],'wp_revision':plan['wp_revision'],
                'fixed_child_exit':case.child_evidence['exit_code'],'authority_unchanged':True,'engineering_accepted':False}),flush=True)
        finally:case.doCleanups()
