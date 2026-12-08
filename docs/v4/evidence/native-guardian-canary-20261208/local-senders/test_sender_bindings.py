"""Prepared sender evidence contracts, NOT_RUN; no SSH/Popen/main effects."""
import copy,importlib.util,json,unittest
from pathlib import Path
from unittest.mock import patch


class SenderBindings(unittest.TestCase):
    def setUp(self):
        self.modules=[]
        for relative in ('copy-controller/run-copy.py','phase-transport/run-phase.py'):
            path=Path(__file__).parent/relative
            spec=importlib.util.spec_from_file_location('sender_'+str(len(self.modules)),path)
            value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);self.modules.append(value)

    def fixture(self,m):
        records={'remote-stdout.log':b'actual-owned-remote-observation-fixture','remote-stderr.log':b''}
        audit=dict(decision='GO_EXACT_GUARDIAN_CANARY_READONLY_PREREQUISITES',source_manifest_sha256=m.SOURCE_MANIFEST_SHA,
            reviewer='/root',remote_observed=True,old_unknowns_preserved=True,prospective_roots_absent=True,runtime_pins_unchanged=True,
            historical_failure_sha256='22690931abdbad7d3fe040b8d62744ba076a3397c2ee55456d06f18b218a66fd',
            historical_installation_sha256='9f0026b75accfc85c3fe34b6ca96622e0de978234eb0acb6eb98b14c6f5e26c1',
            historical_roots=['/home/ubuntu/.local/state/v4-setup/protected-checker-parent-death-diagnostic-20261207','/home/ubuntu/.local/state/v4-setup/protected-checker-parent-death-diagnostic-case-20261207'],
            raw_records={n:dict(sha256=m.digest(b),bytes=len(b)) for n,b in records.items()})
        return audit,records

    def invoke(self,m,audit,records):
        raw=json.dumps(audit,sort_keys=True).encode();review={'readonly_reconciliation_sha256':m.digest(raw)}
        def read(path,limit):return raw if path.name=='review.json' else records[path.name]
        with patch.object(m,'read',side_effect=read):return m.reconcile_binding(review)

    def test_both_sender_original_evidence_binding(self):
        for m in self.modules:
            audit,records=self.fixture(m);self.assertEqual(len(self.invoke(m,audit,records)),64)

    def test_route_and_stdin_are_not_remote_observation(self):
        for m in self.modules:
            audit,records=self.fixture(m);audit['remote_observed']=False
            with self.assertRaises(ValueError):self.invoke(m,audit,records)

    def test_missing_readonly_evidence_blocks(self):
        for m in self.modules:
            with patch.object(m,'read',side_effect=FileNotFoundError):
                with self.assertRaises(FileNotFoundError):m.reconcile_binding({})

    def test_exact_review_hash_required(self):
        for m in self.modules:
            audit,records=self.fixture(m)
            with patch.object(m,'read',return_value=json.dumps(audit).encode()):
                with self.assertRaises(ValueError):m.reconcile_binding({'readonly_reconciliation_sha256':'0'*64})

    def test_changed_raw_bytes_reject(self):
        for m in self.modules:
            audit,records=self.fixture(m);records['remote-stdout.log']+=b'changed'
            with self.assertRaises(ValueError):self.invoke(m,audit,records)

    def test_empty_remote_stdout_reject_even_rehashed(self):
        for m in self.modules:
            audit,records=self.fixture(m);records['remote-stdout.log']=b'';audit['raw_records']['remote-stdout.log']=dict(bytes=0,sha256=m.digest(b''))
            with self.assertRaises(ValueError):self.invoke(m,audit,records)

    def test_historical_failure_installation_and_roots_cannot_be_replaced(self):
        for m in self.modules:
            for key,value in [('historical_failure_sha256','0'*64),('historical_installation_sha256','0'*64),('historical_roots',[])]:
                audit,records=self.fixture(m);audit[key]=value
                with self.assertRaises(ValueError):self.invoke(m,audit,records)

    def test_unknown_or_drifted_state_blocks(self):
        for m in self.modules:
            for key in ('old_unknowns_preserved','prospective_roots_absent','runtime_pins_unchanged'):
                audit,records=self.fixture(m);audit[key]=False
                with self.assertRaises(ValueError):self.invoke(m,audit,records)

    def test_source_manifest_drift_blocks(self):
        for m in self.modules:
            with patch.object(m,'read',return_value=b'changed-source'):
                with self.assertRaises(ValueError):m.source_binding()

    def test_readonly_approval_cannot_self_approve_or_change_scope(self):
        for m in self.modules:
            for key,value in [('reviewer','/root/guardian_source_recovery'),('source_manifest_sha256','0'*64),('decision','SOURCE_GO')]:
                audit,records=self.fixture(m);audit[key]=value
                with self.assertRaises(ValueError):self.invoke(m,audit,records)
