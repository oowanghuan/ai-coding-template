"""Prepared NOT_RUN: owned files/pipes plus fake Popen/kernel, not bwrap GO.

No real subprocess, SSH, namespace, cgroup or checker is started. The raw case
oracle is not recomputed here; fixtures exercise only fixed launch correlation,
release, evidence preservation and failure handling. Actual platform canaries
and six-case checker execution remain separately due.
"""
import copy
from datetime import datetime, timezone
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from framework.quality import expense_checker_launcher as launch


class ExpenseCheckerLauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.control=self.root/'control';self.control.mkdir(mode=0o700)
        self.captures=self.root/'captures';self.captures.mkdir(mode=0o700)
        self.output=self.root/'output';self.output.mkdir(mode=0o700)
        self.records=self.root/'records'
        values=dict(ROOT=self.root,CONTROL=self.control,LAUNCHER=self.control/'checker-launcher.py',
            CHECKER=self.control/'expense_checker.py',CONFIG=self.control/'launch.json',
            REVIEW=self.control/'checker-review.json',CAPTURES=self.captures,OUTPUT=self.output,RECORDS=self.records,
            PYTHON=self.control/'python-fixture',BWRAP=self.control/'bwrap-fixture',STOP=False,
            PYTHON_SHA=launch.sha(b'python fixture, never executed'),BWRAP_SHA=launch.sha(b'bwrap fixture, never executed'))
        scope=patch.multiple(launch,**values);scope.start();self.addCleanup(scope.stop)
        for path,data in ((launch.LAUNCHER,b'exact launcher fixture'),(launch.CHECKER,b'exact checker fixture'),
                          (launch.REVIEW,b'SYNTHETIC review, NOT admission'),(launch.PYTHON,b'python fixture, never executed'),
                          (launch.BWRAP,b'bwrap fixture, never executed')):path.write_bytes(data)
        op='console:original-native:capture'
        relative='capture-'+launch.sha(launch.canonical(op))
        self.capture=self.captures/relative;self.capture.mkdir(mode=0o700)
        self.inputs=self.capture/'inputs';self.inputs.mkdir(mode=0o700);(self.inputs/'subject').mkdir(mode=0o700)
        data={name:launch.canonical({'original':name}) for name in launch.INPUTS}
        data['subject/expense_summary.py']=b'# fixed owned bytes, never executed\n'
        artifact=launch.sha(data['subject/expense_summary.py'])
        self.manifest=dict(format='expense-check-input/2',operation_id=op,invocation_id='inv-original',
            checkpoint_id='checkpoint-original',artifact_sha256=artifact)
        data['expense-check.json']=launch.canonical(self.manifest)
        for name,raw in data.items():(self.inputs/name).write_bytes(raw)
        self.inventory=launch.canonical(dict(format='native-capture-files/1',
            sha256={'inputs/'+name:launch.sha(raw) for name,raw in data.items()}))
        self.request=dict(operation_id=op,invocation_id='inv-original',artifact_sha256=artifact)
        self.result=dict(operation_id=op,relative_path=relative,input_manifest_sha256=launch.sha(data['expense-check.json']),
            files_sha256=launch.sha(self.inventory),checkpoint_id='checkpoint-original',artifact_sha256=artifact,
            provisional=True,engineering_accepted=False)
        (self.capture/'intent.json').write_bytes(launch.canonical(self.request))
        (self.capture/'result.json').write_bytes(launch.canonical(self.result))
        (self.capture/'files.json').write_bytes(self.inventory)
        now=launch.time.time()
        at=lambda n:datetime.fromtimestamp(n,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        self.config=dict(format='protected-expense-launch/1',operation_id=op,capture_relative_path=relative,
            capture_request_sha256=launch.sha(launch.canonical(self.request)),capture_result_sha256=launch.sha(launch.canonical(self.result)),
            capture_files_sha256=launch.sha(self.inventory),input_manifest_sha256=self.result['input_manifest_sha256'],
            inputs_sha256={name:launch.sha(raw) for name,raw in data.items()},checker_sha256=launch.sha(launch.CHECKER.read_bytes()),
            launcher_sha256=launch.sha(launch.LAUNCHER.read_bytes()),review_sha256=launch.sha(launch.REVIEW.read_bytes()),
            created_at=at(now-5),expires_at=at(now+120))
        self.pin=self.publish()

    def publish(self):
        raw=launch.canonical(self.config);launch.CONFIG.write_bytes(raw);return launch.sha(raw)

    def test_exact_original_eight_inputs_and_fixed_roots(self):
        config,inputs,frozen=launch.load(self.pin)
        self.assertEqual(config,self.config);self.assertEqual(inputs,self.inputs)
        self.assertTrue(all(self.inputs/name in frozen for name in launch.INPUTS))
        self.assertFalse((self.root/'launch-intent.json').exists());self.assertFalse(self.records.exists())

    def test_wrong_pin_path_injection_or_extra_fields_refused_before_intent(self):
        with self.assertRaises(ValueError):launch.load('0'*64)
        for key,value in (('capture_relative_path','../store'),('argv',['sh']),('checker_sha256','0'*64)):
            original=copy.deepcopy(self.config);self.config[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):launch.load(self.publish())
            self.config=original
        self.assertFalse((self.root/'launch-intent.json').exists())

    def test_changed_or_extra_input_never_becomes_original_capture(self):
        path=self.inputs/'source-receipt.json';before=path.read_bytes();path.write_bytes(before+b' ')
        with self.assertRaises(ValueError):launch.load(self.pin)
        path.write_bytes(before);(self.inputs/'unexpected').write_bytes(b'extra')
        with self.assertRaises(ValueError):launch.load(self.pin)

    def test_link_hardlink_and_fifo_rejected_without_reading_target(self):
        path=self.inputs/'source-receipt.json';raw=path.read_bytes();path.unlink()
        target=self.root/'target';target.write_bytes(raw);path.symlink_to(target)
        with self.assertRaises(OSError):launch.load(self.pin)
        path.unlink();os.link(target,path)
        with self.assertRaises(ValueError):launch.load(self.pin)
        path.unlink();os.mkfifo(path)
        with self.assertRaises(ValueError):launch.load(self.pin)

    def test_original_capture_operation_checkpoint_and_inventory_must_agree(self):
        self.result['checkpoint_id']='another'
        raw=launch.canonical(self.result);(self.capture/'result.json').write_bytes(raw)
        self.config['capture_result_sha256']=launch.sha(raw)
        with self.assertRaises(ValueError):launch.load(self.publish())

    def test_expired_or_extended_window_refused(self):
        with patch.object(launch.time,'time',return_value=launch.timestamp(self.config['expires_at'])):
            with self.assertRaises(ValueError):launch.load(self.pin)
        self.config['expires_at']='2099-01-01T00:00:00Z'
        with self.assertRaises(ValueError):launch.load(self.publish())

    def test_outer_view_has_exact_inputs_and_only_output_writable(self):
        argv=launch.command(self.inputs,self.config['input_manifest_sha256'],17,18)
        binds=[argv[i+1:i+3] for i,a in enumerate(argv) if a=='--bind']
        self.assertEqual(binds,[[str(self.output),'/output']])
        readonly=[argv[i+1:i+3] for i,a in enumerate(argv) if a=='--ro-bind']
        self.assertEqual({pair[1] for pair in readonly if pair[1].startswith('/input/')},
                         {'/input/'+name for name in launch.INPUTS})
        for forbidden in ('/home','/run','/sys','/var/run/docker.sock'):
            self.assertFalse(any(pair[1]==forbidden for pair in readonly+binds))
        self.assertIn('--as-pid-1',argv);self.assertNotIn('--block-fd',argv)
        self.assertEqual(argv[argv.index('--sync-fd')+1],'17')
        self.assertNotIn('--uid',argv);self.assertNotIn('--gid',argv)

    def inside(self,chunks,manifest_delay=False):
        os_proxy=SimpleNamespace(**{k:getattr(os,k) for k in dir(os)})
        os_proxy.getpid=lambda:1;os_proxy.geteuid=lambda:1000
        reads=iter(chunks);os_proxy.read=lambda *args:next(reads);os_proxy.close=lambda fd:None
        os_proxy.execve=lambda *args:(_ for _ in ()).throw(RuntimeError('fixed exec reached'))
        clock=[100.0]
        def manifest_read(*args):
            if manifest_delay:clock[0]=106.0
            return launch.canonical(self.manifest)
        with patch.object(launch,'os',os_proxy),patch.object(launch.sys,'platform','linux'), \
                patch.object(launch,'time',SimpleNamespace(monotonic=lambda:clock[0])), \
                patch.object(launch.select,'select',return_value=([17],[],[])), \
                patch.object(launch,'read',side_effect=manifest_read):
            launch.inside(17,self.config['input_manifest_sha256'])

    def test_inside_exact_frame_and_eof_required_before_fixed_exec(self):
        with self.assertRaisesRegex(RuntimeError,'fixed exec reached'):self.inside([launch.RELEASE,b''])
        for chunks in ([b''],[launch.RELEASE[:4],b''],[launch.RELEASE+b'x']):
            with self.subTest(chunks=chunks),self.assertRaises(ValueError):self.inside(chunks)

    def test_inside_slow_manifest_read_does_not_renew_release_deadline(self):
        with self.assertRaises(ValueError):self.inside([launch.RELEASE,b''],manifest_delay=True)

    def fake_run(self, *, bind_error=False, cleanup_error=False, eof_bad=False, overflow=False, release_delay=None):
        config,inputs,frozen=launch.load(self.pin)
        owner=self;child=dict(pid=4242,start_ticks=123,pid_namespace={'device':1,'inode':2},
                              status_sha256='a'*64,namespace_pid=1)
        class Process:
            def __init__(self,argv,**kwargs):
                owner.assertTrue((owner.root/'launch-intent.json').exists())
                owner.assertTrue((owner.records/'process-intent.json').exists())
                self.pid=7001;self.returncode=None;self.gate=os.dup(kwargs['pass_fds'][0])
                os.set_blocking(self.gate,False)
                self.stdout=self.pipe(b'original bounded stdout\n')
                self.stderr=self.pipe(b'original bounded stderr\n')
                status=launch.canonical({'child-pid':4242})+b'\n'+launch.canonical({'exit-code':0})+b'\n'
                if eof_bad:status=status.splitlines(keepends=True)[0]
                os.write(kwargs['pass_fds'][1],status)
                owner.process=self
            @staticmethod
            def pipe(raw):
                read,write=os.pipe();os.write(write,raw);os.close(write);return os.fdopen(read,'rb')
            def poll(self):return self.returncode
            def kill(self):
                if cleanup_error:raise OSError('synthetic kill error')
                self.returncode=-9
            def wait(self,timeout):
                if self.gate is not None:
                    try:owner.release=os.read(self.gate,1024)
                    except BlockingIOError:owner.release=b''
                    os.close(self.gate);self.gate=None
                if cleanup_error:raise OSError('synthetic wait error')
                self.returncode=0;return 0
        namespace=(lambda pid:(_ for _ in ()).throw(ValueError('synthetic namespace mismatch'))) if bind_error else \
                  (lambda pid:(child,os.open(os.devnull,os.O_RDONLY)))
        os_proxy=SimpleNamespace(**{k:getattr(os,k) for k in dir(os)})
        sent=False
        def captured_read(fd,size):
            nonlocal sent
            if overflow and hasattr(owner,'process') and fd==owner.process.stdout.fileno() and not sent:
                # One legal full read, then the original pipe's nonempty read
                # exceeds the cumulative bound. No impossible read(size+1).
                sent=True;return b'x'*65536
            return os.read(fd,size)
        os_proxy.read=captured_read
        original_save=launch.save;original_time=launch.time;shift={'wall':0,'monotonic':0}
        clock=SimpleNamespace(monotonic=lambda:original_time.monotonic()+shift['monotonic'],
            time=lambda:original_time.time()+shift['wall'],sleep=original_time.sleep)
        def durable_save(path,raw):
            original_save(path,raw)
            if path==owner.records/'release-intent.json':
                if release_delay=='stop':launch.STOP=True
                elif release_delay is not None:shift[release_delay]=1000
        # Fake only the prospective Ubuntu identity. Actual temp-file ownership
        # checks still use this admitted harness's real unprivileged UID.
        with patch.object(launch,'load',return_value=(config,inputs,frozen)),patch.object(launch,'_platform'),patch.object(launch,'os',os_proxy), \
             patch.object(launch,'time',clock),patch.object(launch,'save',side_effect=durable_save), \
             patch.object(launch.subprocess,'Popen',side_effect=Process), \
             patch.object(launch,'namespace_child',side_effect=namespace),patch.object(launch,'original_absent',return_value=True):
            return launch.run(self.pin)

    def test_stop_or_deadline_during_release_intent_fsync_never_releases(self):
        for fault in ('stop','monotonic','wall'):
            case=ExpenseCheckerLauncherTests('test_exact_original_eight_inputs_and_fixed_roots')
            case.setUp()
            try:
                value=case.fake_run(release_delay=fault)
                with self.subTest(fault=fault):
                    self.assertEqual(value['state'],'unknown');self.assertFalse(value['release_attempted'])
                    self.assertEqual(case.release,b'')
                    self.assertTrue((case.records/'release-intent.json').exists())
                    self.assertIs(value['engineering_accepted'],False)
            finally:case.doCleanups()

    def test_original_process_and_namespace_raw_preserved_without_business_pass_claim(self):
        value=self.fake_run()
        self.assertEqual(value['state'],'process_observed');self.assertEqual(self.release,launch.RELEASE)
        self.assertTrue(value['eof']);self.assertTrue(value['reaped']);self.assertTrue(value['namespace_init_absent'])
        self.assertIsNone(value['checker_result_sha256']);self.assertIs(value['engineering_accepted'],False)
        self.assertEqual((self.records/'stdout').read_bytes(),b'original bounded stdout\n')
        self.assertEqual(launch.parsed((self.root/'launch-result.json').read_bytes()),value)

    def test_original_attempt_not_replayed_even_if_result_missing(self):
        self.fake_run();(self.root/'launch-result.json').unlink()
        with patch.object(launch,'_platform'),patch.object(launch.subprocess,'Popen') as process,self.assertRaises(ValueError):launch.run(self.pin)
        process.assert_not_called();self.assertTrue((self.root/'launch-intent.json').exists())

    def test_namespace_mismatch_never_releases_and_raw_kept(self):
        value=self.fake_run(bind_error=True)
        self.assertEqual(value['state'],'unknown');self.assertFalse(value['release_attempted'])
        self.assertEqual(self.release,b'');self.assertIsNone(value['child'])
        self.assertEqual((self.records/'stdout').read_bytes(),b'original bounded stdout\n')
        self.assertTrue((self.records/'status').read_bytes())

    def test_cleanup_kill_wait_errors_preserve_original_raw_and_unknown(self):
        value=self.fake_run(bind_error=True,cleanup_error=True)
        self.assertEqual(value['state'],'unknown');self.assertFalse(value['reaped'])
        self.assertEqual({row['step'] for row in value['cleanup_errors']},
                         {'kill-original-bwrap','wait-original-bwrap'})
        self.assertEqual((self.records/'stdout').read_bytes(),b'original bounded stdout\n')
        self.assertEqual((self.records/'stderr').read_bytes(),b'original bounded stderr\n')

    def test_missing_outer_exit_status_cannot_be_process_observed(self):
        value=self.fake_run(eof_bad=True)
        self.assertEqual(value['state'],'unknown');self.assertIsNotNone(value['failure'])

    def test_oversized_raw_retains_bounded_prefix_and_explicit_truncation(self):
        value=self.fake_run(overflow=True)
        self.assertEqual(value['state'],'unknown');self.assertTrue(value['output_limit_exceeded'])
        self.assertEqual(value['truncated_streams'],['stdout'])
        observed=65536+len(b'original bounded stdout\n')
        self.assertEqual(value['observed_stream_bytes']['stdout'],observed)
        self.assertEqual((self.records/'stdout').read_bytes(),b'x'*65536)
        self.assertEqual(value['streams']['stdout'],dict(sha256=launch.sha(b'x'*65536),size=65536,
            observed_size=observed,truncated=True))
        self.assertFalse(value['eof']);self.assertFalse(value['engineering_accepted'])

    def test_main_rejects_arbitrary_paths_or_subcommands(self):
        for argv in (['/tmp/other','a'*64],[str(launch.LAUNCHER),'run','a'*64],
                     ['/control/checker-launcher.py','inside','../x','a'*64]):
            with self.subTest(argv=argv),patch.object(launch,'run') as run,self.assertRaises(ValueError):launch.main(argv)
            run.assert_not_called()
