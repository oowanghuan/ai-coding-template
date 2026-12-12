"""Prepared NOT_RUN: exact Docker absence bytes, synthetic producer/consumer.

No Docker/client/checker runs. The future admitted test domain may create owned
Git fixtures and run real producer APIs only against the existing FakeDaemon.
Both accepted stderr dialects remain original evidence, never normalized.
"""
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from framework.quality import linux_contract
from test_linux_quality_receipt import LinuxQualityReceiptTests as V1, CASE
from test_linux_recorder_contract import LinuxRecorderContractTests as V2


CID='a'*64


def current(cid):return ('error: no such object: '+cid+'\n').encode('ascii')
def legacy(cid):return ('Error: No such object: '+cid+'\n').encode('ascii')


@unittest.skipUnless(os.environ.get('V4_TEST_LINUX_ABSENCE_PROTOCOL')=='1',
                     'SOURCE prepared; exact isolated fake-daemon domain required')
class LinuxAbsenceProtocolTests(unittest.TestCase):
    def fixture(self, version):
        obj=(V1 if version==1 else V2)(methodName='runTest')
        self.addCleanup(self.cleanup_fixture,obj)
        obj.setUp()
        return obj

    def cleanup_fixture(self,obj):
        self.assertTrue(obj.doCleanups(), 'owned fixture cleanup failed')

    def with_absence(self,obj,err):
        original=obj.recorder._capture
        def capture(argv,*args,**kwargs):
            stdout,stderr,code,eof,error=original(argv,*args,**kwargs)
            if argv[5:]==['inspect',obj.daemon.case_id] and code==1:
                stderr=err(obj.daemon.case_id)
            return stdout,stderr,code,eof,error
        return patch.object(obj.recorder,'_capture',capture)

    def records(self,obj,err=current):
        obj.register_plan()
        with self.with_absence(obj,err):obj.records()
        return obj.trusted/'records'/CASE

    def change_cleanup(self,obj,updates):
        directory=obj.trusted/'records'/CASE
        cleanup=json.loads((directory/'cleanup.json').read_bytes());cleanup.update(updates)
        raw=json.dumps(cleanup,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
        (directory/'cleanup.json').write_bytes(raw)
        terminal=json.loads((directory/'terminal.json').read_bytes())
        terminal['cleanup_sha256']=linux_contract.base.digest(raw)
        (directory/'terminal.json').write_bytes(linux_contract.base.canonical(terminal))

    def test_both_helpers_accept_only_two_exact_container_dialects(self):
        obj=self.fixture(2)
        for checker in (obj.recorder.container_absent,linux_contract.container_absent):
            for stderr in (current(CID),legacy(CID)):
                with self.subTest(checker=checker.__module__,stderr=stderr):
                    self.assertIs(checker(1,b'[]\n',stderr,CID),True)

    def test_typed_exit_stdout_id_and_full_error_line_reject_near_matches(self):
        obj=self.fixture(2);valid=current(CID)
        variants=[(0,b'[]\n',valid,CID),(True,b'[]\n',valid,CID),(1.0,b'[]\n',valid,CID),
            (1,b'[]',valid,CID),(1,b'[]\r\n',valid,CID),(1,'[]\n',valid,CID),
            (1,bytearray(b'[]\n'),valid,CID),(1,b'[]\n',valid.decode(),CID),
            (1,b'[]\n',bytearray(valid),CID),(1,b'[]\n',valid[:-1],CID),
            (1,b'[]\n',b' '+valid,CID),(1,b'[]\n',valid+b'additional\n',CID),
            (1,b'[]\n',valid.replace(b'error:',b'Error:'),CID),
            (1,b'[]\n',valid.replace(b'no such object',b'no such container'),CID),
            (1,b'[]\n',current('b'*64),CID),(1,b'[]\n',current(CID.upper()),CID.upper()),
            (1,b'[]\n',current(CID[:-1]),CID[:-1]),(1,b'[]\n',valid,'container-name'),
            (1,b'[]\n',valid,CID+'\n'),(1,b'[]\n',valid,None)]
        for checker in (obj.recorder.container_absent,linux_contract.container_absent):
            for index,args in enumerate(variants):
                with self.subTest(checker=checker.__module__,index=index):self.assertIs(checker(*args),False)

    def test_producer_current_raw_receipt_and_v2_gate_keep_exact_bytes(self):
        obj=self.fixture(2);directory=self.records(obj,current);raw=current(obj.daemon.case_id)
        self.assertEqual((obj.trusted/'record-logs/05.stderr').read_bytes(),raw)
        cleanup=json.loads((directory/'cleanup.json').read_bytes())
        self.assertEqual(cleanup['absent_stderr'].encode(),raw)
        op=json.loads((obj.trusted/'record-operation.json').read_bytes())
        self.assertEqual(op['steps'][5]['stderr_sha256'],linux_contract.base.digest(raw))
        self.assertEqual(op['steps'][5]['stderr_size'],len(raw))
        before=(directory/'cleanup.json').read_bytes();obj.collect()
        self.assertEqual(obj.gate()['status'],'passed')
        self.assertEqual((directory/'cleanup.json').read_bytes(),before)
        self.assertEqual((obj.trusted/'record-logs/05.stderr').read_bytes(),raw)

    def test_producer_legacy_raw_receipt_and_v2_gate_remain_compatible(self):
        obj=self.fixture(2);directory=self.records(obj,legacy);raw=legacy(obj.daemon.case_id)
        self.assertEqual(json.loads((directory/'cleanup.json').read_bytes())['absent_stderr'].encode(),raw)
        self.assertEqual((obj.trusted/'record-logs/05.stderr').read_bytes(),raw)
        obj.collect();self.assertEqual(obj.gate()['status'],'passed')

    def test_producer_near_match_preserves_unknown_and_original_error_without_terminal(self):
        obj=self.fixture(2);obj.register_plan()
        def malformed(cid):return ('Error: no such object: '+cid+'\n').encode()
        with self.with_absence(obj,malformed),self.assertRaises(ValueError):obj.records()
        original=(obj.trusted/'record-operation.json').read_bytes()
        self.assertEqual(json.loads(original)['state'],'unknown')
        self.assertFalse((obj.trusted/'records'/CASE/'terminal.json').exists())
        self.assertEqual((obj.trusted/'record-logs/05.stderr').read_bytes(),malformed(obj.daemon.case_id))
        count=len(obj.daemon.calls);registration=(obj.trusted/'final-registration.json').read_bytes()
        with self.assertRaises(ValueError):obj.recorder.record(linux_contract.base.digest(registration))
        self.assertEqual((obj.trusted/'final-registration.json').read_bytes(),registration)
        self.assertEqual(len(obj.daemon.calls),count)
        self.assertEqual((obj.trusted/'record-operation.json').read_bytes(),original)

    def test_v1_consumes_current_and_legacy_without_normalizing_cleanup(self):
        for dialect in (current,legacy):
            obj=self.fixture(1);obj.register_plan();obj.records()
            directory=obj.trusted/'records'/CASE;cid=json.loads((directory/'cleanup.json').read_bytes())['cid']
            self.change_cleanup(obj,dict(absent_stderr=dialect(cid).decode()))
            before=(directory/'cleanup.json').read_bytes();obj.collect()
            self.assertEqual(obj.gate()['status'],'passed')
            self.assertEqual((directory/'cleanup.json').read_bytes(),before)

    def test_v1_and_v2_consumers_reject_unknown_exit_eof_wrong_id_and_error_aliases(self):
        for version in (1,2):
            for variant in range(6):
                obj=self.fixture(version)
                if version==1:obj.register_plan();obj.records()
                else:self.records(obj,current)
                directory=obj.trusted/'records'/CASE;cid=json.loads((directory/'cleanup.json').read_bytes())['cid']
                changes=[dict(absent_exit_code=True),dict(absent_stdout='[]'),
                    dict(absent_stderr=('Error: no such object: '+cid+'\n')),
                    dict(absent_stderr=current('f'*64).decode()),dict(stdout_eof=False),dict(state='unknown')]
                self.change_cleanup(obj,changes[variant]);before=(directory/'cleanup.json').read_bytes()
                with self.subTest(version=version,variant=variant),self.assertRaises(ValueError):obj.collect()
                self.assertFalse((obj.trusted/'evidence.json').exists())
                self.assertTrue((obj.trusted/'aggregation-intent.json').is_file())
                self.assertEqual((directory/'cleanup.json').read_bytes(),before)

    def test_valid_dialect_replacement_cannot_bypass_v2_original_raw_log_hash(self):
        obj=self.fixture(2);self.records(obj,current);obj.collect()
        self.assertEqual(obj.gate()['status'],'passed')
        # Both strings are individually supported, but changing original bytes
        # without the original operation receipt is still evidence drift.
        path=obj.trusted/'record-logs/05.stderr';path.write_bytes(legacy(obj.daemon.case_id))
        self.assertEqual(obj.gate()['status'],'unverifiable')
