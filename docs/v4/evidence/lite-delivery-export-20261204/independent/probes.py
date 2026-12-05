"""Non-author probes; imports allowed only in fresh credentialless A01."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
import test_lite_delivery as fixture
from framework.lite import delivery
from framework.local.storage import atomic_json

class IndependentDeliveryTests(unittest.TestCase):
    for name in ('state','reset_before','request','setUp','change','export'):
        locals()[name]=getattr(fixture.DeliveryTests,name)
    del name

    def emit(self,**facts):
        print(json.dumps({'independent_delivery_probe':self._testMethodName,**facts}),flush=True)

    def rejected(self):
        before=self.state_path.read_bytes()
        with self.assertRaises((ValueError,OSError,KeyError,TypeError)):self.export()
        self.assertEqual(self.state_path.read_bytes(),before)

    def cli(self,path):
        return subprocess.run([sys.executable,'-B','-S',str(fixture.ROOT/'scripts/v4_lite.py'),
            'export-delivery','--root',str(self.root),'--input',str(path)],capture_output=True,text=True,timeout=20)

    def test_multiple_exports_preserve_authority_and_acceptance(self):
        snapshots=[self.export() for _ in range(3)]
        self.assertEqual(snapshots[0],snapshots[1]);self.assertEqual(snapshots[0],snapshots[2])
        self.assertEqual(self.before,self.state_path.read_bytes())
        self.assertFalse(self.state()['operations']['submit']['result']['accepted'])
        self.emit(export_count=3,authority_writes=0,engineering_accepted=False)

    def test_ambiguous_receipt_and_forged_owner_provenance_rejected(self):
        original=self.state()
        variants=[]
        value=copy.deepcopy(original);value['operations']['duplicate-submit']=copy.deepcopy(value['operations']['submit']);variants.append(value)
        for name,action,req in [('registered','register-document-task','registration'),('authorized','authorize-document-task','authorization')]:
            value=copy.deepcopy(original);row=value['operations'][name];row['actor']='document-author'
            row['intent']=delivery.fingerprint(dict(action=action,payload=self.export_request[req]['payload'],actor=row['actor']))
            variants.append(value)
        for value in variants:
            atomic_json(self.state_path,value);self.rejected()
        self.emit(rejected_variants=len(variants),authority_writes_by_export=0)

    def test_current_grant_mutations_and_stale_fence_rejected(self):
        original=self.state();wp=self.wp_id
        variants=[]
        for field,value in [('allowed_paths',['docs/other.md']),('external_effects',['network']),('environment_refs',[]),('expires_at','2099-01-01T00:00:00Z')]:
            s=copy.deepcopy(original);grant=next(g for g in s['snapshot']['authorizations'] if g['id'].startswith('auth-document-'));grant[field]=value;variants.append(s)
        s=copy.deepcopy(original);s['tokens'][wp]+=1;variants.append(s)
        s=copy.deepcopy(original);s['deliveries'][wp]['token']+=1;variants.append(s)
        s=copy.deepcopy(original);s['workspaces'][self.credentials['workspace_id']]['run']['pid']=True;variants.append(s)
        for s in variants:
            atomic_json(self.state_path,s);self.rejected()
        self.emit(rejected_variants=len(variants),stale_or_malformed_admission_rejected=True)

    def test_receipt_revision_order_and_noncommitted_status_rejected(self):
        original=self.state()
        for name,field,value in [('registered','revision',original['operations']['submit']['revision']),('authorized','status','pending'),('submit','revision',original['revision']+1)]:
            s=copy.deepcopy(original);s['operations'][name][field]=value;atomic_json(self.state_path,s);self.rejected()
        self.emit(rejected_variants=3)

    def test_authority_duplicate_and_nonfinite_json_rejected(self):
        original=self.before
        variants=[b'{"revision":0,'+original.lstrip()[1:], original.rstrip()[:-1]+b',"independent_nonfinite":NaN}']
        for raw in variants:
            self.state_path.write_bytes(raw);self.rejected()
        self.emit(rejected_variants=2,authority_writes_by_export=0)

    def test_cli_nonfinite_and_hardlinked_request_rejected(self):
        path=self.root.parent/'independent-input.json'
        for raw in ['{"value":NaN}','{"value":Infinity}','{"value":-Infinity}']:
            path.write_text(raw);result=self.cli(path);self.assertEqual(result.returncode,2);self.assertIn('nonfinite',result.stderr);self.assertEqual(result.stdout,'')
        path.write_text(json.dumps(self.export_request));os.link(path,path.with_name('independent-alias.json'))
        result=self.cli(path);self.assertEqual(result.returncode,2);self.assertEqual(result.stdout,'');self.assertEqual(self.before,self.state_path.read_bytes())
        self.emit(rejected_nonfinite_inputs=3,hardlinked_request_rejected=True,authority_writes=0)

    def test_authority_hardlink_and_symlink_rejected(self):
        original=self.state_path.with_name('independent-original.json');os.link(self.state_path,original)
        self.rejected();original.unlink()
        self.state_path.rename(original);self.state_path.symlink_to(original)
        self.rejected();self.emit(linked_authority_rejected=True)

    def test_nonregular_traversal_and_oversized_artifacts_rejected(self):
        self.artifact.unlink();os.mkfifo(self.artifact);self.rejected()
        self.artifact.unlink();self.artifact.write_bytes(b'x'*65537);self.rejected()
        with self.assertRaises(ValueError):delivery.regular(self.artifact.parent/'..'/'docs'/'welcome.md',65536)
        self.assertEqual(self.before,self.state_path.read_bytes());self.emit(rejected_variants=3,authority_writes=0)

    def test_inplace_edit_between_descriptor_stats_rejected(self):
        real=delivery.os.fstat;wanted=self.artifact.stat();edits=[]
        def changed(fd):
            value=real(fd)
            if value.st_ino==wanted.st_ino and value.st_dev==wanted.st_dev and not edits:
                edits.append(True);self.artifact.write_bytes(fixture.CONTENT+b'late')
            return value
        with patch.object(delivery.os,'fstat',side_effect=changed):self.rejected()
        self.assertEqual(len(edits),1);self.emit(descriptor_edit_rejected=True,authority_writes=0)

    def test_final_state_capture_detects_change_after_final_artifact_read(self):
        read=delivery.regular;artifact_reads=[]
        def change(path,limit):
            data=read(path,limit)
            if Path(path)==self.artifact:
                artifact_reads.append(True)
                if len(artifact_reads)==3:
                    s=self.state();s['snapshot']['project']['paused']=True;atomic_json(self.state_path,s)
            return data
        with patch.object(delivery,'regular',side_effect=change),self.assertRaisesRegex(ValueError,'final capture'):self.export()
        self.assertEqual(len(artifact_reads),3);self.assertTrue(self.state()['snapshot']['project']['paused'])
        self.emit(final_authority_change_rejected=True,concurrent_change_preserved=True)

    def test_expired_at_first_binding_read_cannot_export(self):
        expiry=self.export_request['authorization']['payload']['expires_at']
        with patch.object(delivery,'now',return_value=expiry):self.rejected()
        self.emit(expired_grant_rejected=True,authority_writes=0)

    def test_late_file_edit_documents_cooperative_not_atomic_capture(self):
        read=delivery.regular;artifact_reads=[]
        def change(path,limit):
            data=read(path,limit)
            if Path(path)==self.artifact:
                artifact_reads.append(True)
                if len(artifact_reads)==3:self.artifact.write_bytes(b'concurrent edit after last observation')
            return data
        with patch.object(delivery,'regular',side_effect=change):captured=self.export()
        self.assertEqual(captured['delivery_bytes'],fixture.CONTENT)
        self.assertNotEqual(self.artifact.read_bytes(),captured['delivery_bytes'])
        self.assertEqual(self.before,self.state_path.read_bytes())
        self.emit(captured_original_submitted_bytes=True,live_file_after_final_observation_differs=True,atomic_writer_seal=False,authority_writes=0)
