"""Prepared NOT_RUN: real owned capture/Store/Git/files, fake case transport.

The fake records deliberately report oracle-derived values; they are contract
fixtures, never evidence of real candidate success or namespace/stop admission.
No bwrap, native provider, HTTP server, real signal or service is started.
"""
import copy
from datetime import datetime,timezone
import os
from pathlib import Path
import tempfile
from types import ModuleType,SimpleNamespace
import unittest
from unittest.mock import patch

import test_native_check_result as old_fixture
from framework.quality import expense_checker as checker
from framework.quality import expense_checker_launcher as launch
from framework.quality import expense_checker_single as product
from framework.lite import native_check_result as consumer
from framework.lite import native_check_driver as driver


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires exact admitted owned fixture domain')
class SingleLevelResultTests(unittest.TestCase):
    def setUp(self):
        self.f=old_fixture.NativeCheckResultTests('test_actual_capture_producer_consumer_preserves_original_state')
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name).resolve()
        control=self.root/'control';control.mkdir(mode=0o700)
        output=self.root/'output';output.mkdir(mode=0o700)
        values=dict(ROOT=self.root,CONTROL=control,LAUNCHER=control/'checker-launcher.py',CHECKER=control/'expense_checker.py',
            SINGLE=control/'expense_checker_single.py',CONFIG=control/'launch.json',REVIEW=control/'checker-review.json',
            CAPTURES=self.f.fixture.exports,OUTPUT=output,RECORDS=self.root/'records',
            PYTHON=control/'python-fixture',BWRAP=control/'bwrap-fixture',STOP=False,
            PYTHON_SHA=launch.sha(b'synthetic Python pin'),BWRAP_SHA=launch.sha(b'synthetic bwrap pin'))
        scope=patch.multiple(launch,**values);scope.start();self.addCleanup(scope.stop)
        repo=Path(__file__).resolve().parents[2]
        for path,name in [(launch.LAUNCHER,'expense_checker_launcher.py'),(launch.CHECKER,'expense_checker.py'),(launch.SINGLE,'expense_checker_single.py')]:
            path.write_bytes((repo/'framework/quality'/name).read_bytes())
        launch.REVIEW.write_bytes(self.f.fixture.bridge.review)
        launch.PYTHON.write_bytes(b'synthetic Python pin');launch.BWRAP.write_bytes(b'synthetic bwrap pin')
        original=self.f.fixture.exports/self.f.result['relative_path']
        stamp=lambda n:datetime.fromtimestamp(n,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        now=launch.time.time()
        self.config=dict(format='protected-expense-launch/2',operation_id=self.f.request['operation_id'],
            capture_relative_path=self.f.result['relative_path'],capture_request_sha256=launch.sha((original/'intent.json').read_bytes()),
            capture_result_sha256=launch.sha((original/'result.json').read_bytes()),capture_files_sha256=launch.sha((original/'files.json').read_bytes()),
            input_manifest_sha256=self.f.result['input_manifest_sha256'],inputs_sha256={n:launch.sha((self.f.inputs/n).read_bytes()) for n in launch.INPUTS},
            checker_sha256=launch.sha(launch.CHECKER.read_bytes()),launcher_sha256=launch.sha(launch.LAUNCHER.read_bytes()),
            single_sha256=launch.sha(launch.SINGLE.read_bytes()),review_sha256=launch.sha(launch.REVIEW.read_bytes()),
            created_at=stamp(now-5),expires_at=stamp(now+120))
        raw=launch.canonical(self.config);launch.CONFIG.write_bytes(raw);self.pin=launch.sha(raw)
        self.output=launch.OUTPUT/'expense-check'
        self.request=dict(config=self.config,config_sha256=self.pin)

    def produce(self,last='passed'):
        config,inputs,frozen=launch.load(self.pin)
        # Match the production dedicated trusted-source loader. Copying a module
        # dict would leave functions bound to the old module's /input globals.
        isolated=ModuleType('fixed_checker_test_instance')
        exec(compile(launch.CHECKER.read_bytes(),str(launch.CHECKER),'exec'),isolated.__dict__)
        def fake_capture(root,config,pin,inputs,deadline,c,l):
            index=c.IDS.index(root.name);case=self.f.cases[index]
            csv_pin=l.sha((root/'input.csv').read_bytes())
            argv=product.command(inputs,root,17,18,self.f.result['artifact_sha256'],csv_pin,l.LAUNCHER,config['expires_at'])
            l.save(root/'intent.json',l.canonical(dict(format='expense-case-intent/2',operation_id=config['operation_id']+':'+root.name,
                registration_sha256=pin,argv=argv,input_sha256=csv_pin,state='attempted')))
            code,stderr=(0,b'') if 'expected' in case else (1,b'invalid input\n')
            if 'expected' in case:l.save(root/'work/output.json',c.encoded(case['expected']))
            if index==5 and last=='failed':stderr=b''
            child=dict(pid=5000+index,start_ticks=100+index,pid_namespace={'device':5,'inode':10000+index},status_sha256='a'*64,namespace_pid=1)
            namespace=l.canonical(child)
            release=l.canonical(dict(child=child,frame_sha256=l.sha(l.RELEASE),operation_id=config['operation_id']+':'+root.name,registration_sha256=pin))
            streams={'stdout':b'synthetic stdout','stderr':stderr,'status':c.encoded({'child-pid':child['pid']})+c.encoded({'exit-code':code})}
            l.save(root/'namespace-observed.json',namespace);l.save(root/'release-intent.json',release)
            for name,data in streams.items():l.save(root/('bwrap-status' if name=='status' else name),data)
            domain=dict(format='expense-case-domain/2',registration_sha256=pin,operation_id=config['operation_id']+':'+root.name,
                case_id=root.name,child=child,release_attempted=True,namespace_init_absent=True,
                namespace_observation_sha256=l.sha(namespace),release_intent_sha256=l.sha(release),
                streams={n:dict(sha256=l.sha(data),size=len(data),observed_size=len(data),truncated=False) for n,data in streams.items()},
                cleanup_errors=[],state='stopped_observed',writer_stop_confirmed=False)
            obs=dict(exit_code=code,eof=True,reaped=True,stop_reason=None,whole_domain_stop='not_asserted',duration_seconds=.01,
                attempted_at_ns=1000+index*100,finished_at_ns=1050+index*100,supervisor_pid=6000+index,
                launch_attempted=True,output_limit_exceeded=False,timed_out=False,cleanup_errors=[])
            if index==5 and last=='unknown':
                domain['state']='unknown';domain['namespace_init_absent']=False;obs['stop_reason']='SyntheticUnknown'
            l.save(root/'domain.json',l.canonical(domain))
            return obs,domain,stderr,streams['status']
        with patch.object(product,'capture',side_effect=fake_capture), \
             patch.object(product,'subprocess',SimpleNamespace(Popen=lambda *a,**k:(_ for _ in ()).throw(AssertionError('no subprocess')))):
            self.outer=product.run(self.pin,config,inputs,frozen,isolated,launch)
        self.reader=consumer.NativeCheckResultReader(capture_bridge=self.f.fixture.bridge,output_root=self.output)
        self.result_pin=launch.sha((self.output/'result.json').read_bytes())
        return self.outer

    def read(self):
        return self.reader.read(capture_request=self.f.request,capture_result=self.f.result,expected_result_sha256=self.result_pin)

    def test_original_capture_through_actual_v2_file_producer_reader_and_caller_stop_check(self):
        before=self.f.fixture.state();outer=self.produce();value=self.read()
        self.assertEqual((value['status'],value['passed'],value['total']),('passed',6,6))
        self.assertEqual(driver.observed_single_cases(outer,self.request),self.result_pin)
        self.assertNotIn('namespace_init_absent',outer);self.assertTrue(outer['all_six_cases_stopped'])
        self.assertEqual(self.f.fixture.state(),before);self.assertFalse(value['source_stop_verified'])
        self.assertEqual(checker.INPUT,Path('/input'));self.assertEqual(checker.OUTPUT,Path('/output/expense-check'))

    def test_business_failure_with_all_six_stopped_is_observed_not_unknown(self):
        outer=self.produce('failed');value=self.read()
        self.assertEqual((value['status'],value['passed']),('failed',5));self.assertEqual(outer['state'],'process_observed')
        self.assertEqual(driver.observed_single_cases(outer,self.request),self.result_pin)

    def test_last_case_unknown_cannot_be_replaced_by_successful_controller_exit(self):
        outer=self.produce('unknown')
        self.assertTrue(outer['controller_completed']);self.assertFalse(outer['all_six_cases_stopped']);self.assertEqual(outer['state'],'unknown')
        with self.assertRaises(ValueError):self.read()
        with self.assertRaises(ValueError):driver.observed_single_cases(outer,self.request)

    def test_summary_all_stopped_cannot_hide_missing_original_case_record(self):
        outer=self.produce();(self.output/checker.IDS[-1]/'domain.json').unlink()
        with self.assertRaises((ValueError,OSError)):driver.observed_single_cases(outer,self.request)
        with self.assertRaises((ValueError,OSError)):self.read()

    def test_repinned_domain_summary_cannot_hide_changed_raw_namespace_identity(self):
        outer=self.produce();root=self.output/checker.IDS[-1]
        raw=(root/'namespace-observed.json').read_bytes();(root/'namespace-observed.json').write_bytes(raw+b' ')
        with self.assertRaises(ValueError):driver.observed_single_cases(outer,self.request)
        with self.assertRaises(ValueError):self.read()

    def test_v1_outer_namespace_summary_is_not_v2_all_case_stop_evidence(self):
        outer=self.produce();changed=dict(outer,format='protected-expense-observation/1',namespace_init_absent=True)
        with self.assertRaises(ValueError):driver.observed_single_cases(changed,self.request)

    def test_complete_history_read_does_not_renew_expired_window_or_launch(self):
        outer=self.produce()
        with patch.object(launch.time,'time',return_value=launch.timestamp(self.config['expires_at'])+1000), \
             patch.object(product,'capture',side_effect=AssertionError('no replay')):
            self.assertEqual(self.read()['status'],'passed')
            self.assertEqual(driver.observed_single_cases(outer,self.request),self.result_pin)
            with self.assertRaises(ValueError):launch.load(self.pin)

    def test_partial_original_result_remains_consumed_without_retry(self):
        self.produce();(self.root/'launch-result.json').unlink()
        with patch.object(product,'capture',side_effect=AssertionError('must not retry')) as capture,self.assertRaises(ValueError):
            product.run(self.pin,self.config,self.f.inputs,{},checker,launch)
        capture.assert_not_called();self.assertTrue((self.root/'launch-intent.json').exists())
