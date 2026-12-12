"""SOURCE prepared tests; synthetic daemon bytes, never actual Docker/admission.

The future isolated test imports the real standalone recorder and replaces only
its pipe-capture boundary. Original intent/fsync/log/receipt code still runs.
No host import/run is authorized by the existence of these tests.
"""
from contextlib import contextmanager
import copy
from datetime import datetime, timezone
import importlib.util
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tarfile
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / 'framework/quality/linux_document_recorder.py'


class FakeDaemon:
    """Finite synthetic CLI transcript, explicitly not an OS protection oracle."""
    python_bytes = b'synthetic cached Python binary\n'
    seed_id = 'b' * 64
    image_id = 'c' * 64
    case_id = 'd' * 64

    def __init__(self, module):
        self.module = module
        self.original_capture = module._capture
        self.now = datetime(2026, 12, 7, 0, 0, 10, tzinfo=timezone.utc).timestamp()
        self.calls = []
        self.fail_label = None
        self.expire_label = None
        self.stdout = b'The document identifies an explicit finite verification boundary.\n'
        self.stderr = b''
        self.exit_code = 0
        self.seed = self.case = None
        self.removed = False
        self.files = {}
        self.base = dict(Id='sha256:' + module.BASE_IMAGE, Os='linux', Architecture='arm64',
            RootFS=dict(Type='layers',Layers=['sha256:'+'e'*64]),Config=dict(Cmd=['/bin/bash'],Labels={}))
        self.derived = None

    def utc(self):
        return datetime.fromtimestamp(self.now, timezone.utc).isoformat()

    @staticmethod
    def archive(name, raw):
        output=io.BytesIO()
        with tarfile.open(fileobj=output,mode='w',format=tarfile.USTAR_FORMAT) as archive:
            item=tarfile.TarInfo(name);item.mode=0o444;item.size=len(raw)
            archive.addfile(item,io.BytesIO(raw))
        return output.getvalue()

    @staticmethod
    def options(args, option):
        return [args[i+1] for i,item in enumerate(args[:-1]) if item==option]

    def capture(self, argv, data, timeout, maximum, cleanup, absolute):
        m=self.module
        record=m.T/'record-operation.json'
        journal=record if record.exists() else m.T/'preparation/operation.json'
        op=json.loads(journal.read_bytes());row=op['steps'][-1]
        # Assert actual original journal was durable/visible before every fake effect.
        assert row['state']=='intent' and row['argv']==argv and op['pending_effect']==row['label']
        assert row['input_sha256']==m.digest(data)
        self.calls.append(dict(label=row['label'],argv=list(argv),data=data,cleanup=cleanup,absolute=absolute))
        args=argv[5:]; label=row['label']
        if self.fail_label==label:
            return b'partial synthetic observation',b'',None,{'stdout':False,'stderr':False},'SyntheticCaptureUnknown'
        if self.expire_label==label:
            self.now=absolute+1
        output=b'';error=b'';code=0
        if args[:2]==['image','inspect']:
            image=self.base if args[2]=='sha256:'+m.BASE_IMAGE else self.derived
            output=m.canonical([image])
        elif args[0]=='create' and '-i' not in args:
            labels=dict(s.split('=',1) for s in self.options(args,'--label'))
            self.seed=dict(Id=self.seed_id,Name='/'+self.options(args,'--name')[0],Image='sha256:'+m.BASE_IMAGE,
                Config=dict(self.base['Config'],Labels=labels),Mounts=[],
                HostConfig=dict(NetworkMode='none',Privileged=False,Binds=None,VolumesFrom=None),
                State=dict(Status='created',Running=False,Pid=0,StartedAt=m.ZERO_TIME))
            output=(self.seed_id+'\n').encode()
        elif args[:3]==['cp','-a','-']:
            with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
                for item in archive.getmembers():
                    if item.isreg():self.files['/'+item.name]=archive.extractfile(item).read()
        elif args[0]=='cp':
            path=args[1].split(':',1)[1]
            value=self.python_bytes if path=='/usr/bin/python3.12' else self.files[path]
            output=self.archive(Path(path).name,value)
        elif args[0]=='diff':
            paths={'/T','/T/subject','/C',*self.files}
            output=('\n'.join('A '+path for path in sorted(paths))+'\n').encode()
        elif args[0]=='commit':
            self.derived=copy.deepcopy(self.base);self.derived['Id']='sha256:'+self.image_id
            self.derived['RootFS']['Layers'].append('sha256:'+'f'*64)
            self.derived['Config']['Labels'].update(self.seed['Config']['Labels'])
            self.derived['Config']['Labels']['desktop.docker.io/ports.scheme']='v2'
            output=('sha256:'+self.image_id+'\n').encode()
        elif args[0]=='create':
            labels=dict(s.split('=',1) for s in self.options(args,'--label'))
            identity=labels['v4.case']; self.removed=False
            self.case=dict(Id=self.case_id,Name='/'+self.options(args,'--name')[0],Image='sha256:'+self.image_id,
                Created=self.utc(),Mounts=[],
                Config=dict(Labels=labels,User='65534:65534',Hostname='v4-quality-case',Entrypoint=['/usr/bin/python3'],
                    Cmd=['-I','-B','-S','/T/subject/check.py'],WorkingDir='/C/'+identity,OpenStdin=True,Tty=False,
                    Volumes=None,Env=self.options(args,'--env')),
                HostConfig=dict(NetworkMode='none',ReadonlyRootfs=True,Privileged=False,PidMode='',IpcMode='private',
                    CapAdd=None,CapDrop=['ALL'],SecurityOpt=['no-new-privileges:true'],PidsLimit=32,
                    Memory=268435456,MemorySwap=268435456,NanoCpus=1000000000,ShmSize=16777216,
                    PortBindings={},Binds=None,VolumesFrom=None,Devices=[],DeviceRequests=None,
                    Tmpfs={'/C/'+identity:'rw,noexec,nosuid,nodev,size=16m,mode=700,uid=65534,gid=65534'},
                    LogConfig={'Type':'none','Config':{}},RestartPolicy={'Name':'no','MaximumRetryCount':0}),
                State=dict(Status='created',Running=False,Pid=0,StartedAt=m.ZERO_TIME,
                    Dead=False,Restarting=False,OOMKilled=False))
            output=(self.case_id+'\n').encode()
        elif args[0]=='inspect':
            if args[1]==self.seed_id:output=m.canonical([self.seed])
            elif self.case is not None and not self.removed and args[1] in (self.case_id,self.case['Name'][1:]):
                output=m.canonical([self.case])
            else:output=b'[]\n';error=('Error: No such object: '+args[1]+'\n').encode();code=1
        elif args[:2]==['start','-ai']:
            start=self.utc();self.now+=.01
            self.case['State'].update(Status='exited',Running=False,Pid=0,StartedAt=start,
                FinishedAt=self.utc(),ExitCode=self.exit_code)
            output,error,code=self.stdout,self.stderr,self.exit_code
        elif args[0]=='stop':
            self.case['State'].update(Status='exited',Running=False,Pid=0)
            output=(self.case_id+'\n').encode()
        elif args[0]=='rm':
            assert args[1]==self.case_id and self.case is not None and not self.removed
            self.removed=True;output=(self.case_id+'\n').encode()
        else:raise AssertionError('unlisted fake daemon command')
        if len(output)>maximum:
            return output[:maximum],error,code,{'stdout':False,'stderr':True},'SyntheticOutputLimit'
        return output,error,code,{'stdout':True,'stderr':True},None


@contextmanager
def fake_recorder(base):
    """Caller creates BASE/T inputs; returns real module plus one fake daemon.

    Does not call dependencies/main or provide external authorization. The only
    execution replacement is _capture; wallclock fixed at 00:00:10 UTC and can
    be advanced explicitly through daemon.now. Popen is forbidden as a backstop.
    """
    spec=importlib.util.spec_from_file_location('synthetic_standalone_recorder',SOURCE)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    base=Path(base).resolve();module.BASE=base;module.T=base/'T'
    daemon=FakeDaemon(module)
    def forbidden(*args,**kwargs):raise AssertionError('real process forbidden')
    clock=SimpleNamespace(time=lambda:daemon.now,monotonic=module.time.monotonic)
    process_api=SimpleNamespace(Popen=forbidden,TimeoutExpired=module.subprocess.TimeoutExpired,
        PIPE=module.subprocess.PIPE)
    with patch.object(module,'_capture',daemon.capture),patch.object(module,'utc',daemon.utc), \
         patch.object(module,'time',clock),patch.object(module,'subprocess',process_api):
        yield module,daemon


def prepare_fixture(args, module, daemon, *, run=True):
    """Adapt an existing original capsule fixture, then run actual prepare code.

    All registration/review pins are clearly synthetic test inputs; this never
    approves an OS domain. Existing T and BASE/C must belong to the caller.
    """
    m=module; t=m.T
    assert Path(args['trusted_root'])==t and Path(args['scratch_root'])==m.BASE/'C'
    source=SOURCE.read_bytes();(m.BASE/'recorder.py').write_bytes(source);(t/'recorder.py').write_bytes(source)
    args['domain']['recorder_sha256']=args['reviewed']['recorder_sha256']=m.digest(source)
    args['domain']['python_sha256']=m.digest(daemon.python_bytes)
    runtime=dict(format='linux-document-base-runtime/1',base_image_sha256=m.BASE_IMAGE,
        python_sha256=args['domain']['python_sha256'],python_version=args['domain']['python_version'])
    review=m.canonical(dict(format='synthetic-preparation-review/1',actual_approval=False))
    (t/'prepare-review.json').write_bytes(review);(t/'runtime-input.json').write_bytes(m.canonical(runtime))
    config=dict(format='linux-document-recorder-preparation/1',run_id=args['run_id'],case_id=args['oracle']['tests'][0]['id'],
        base_image_sha256=m.BASE_IMAGE,**{k:args['reviewed'][k] for k in
        ('capsule_sha256','binding_sha256','oracle_sha256','controller_sha256','recorder_sha256')},
        prepare_review_sha256=m.digest(review),runtime_sha256=m.digest(m.canonical(runtime)),
        created_at=datetime.fromtimestamp(daemon.now-1,timezone.utc).isoformat(),
        expires_at=datetime.fromtimestamp(daemon.now+599,timezone.utc).isoformat())
    raw=m.canonical(config);(t/'preparation.json').write_bytes(raw)
    if not run:return m.digest(raw)
    manifest=m.prepare(m.digest(raw))
    args['domain'].update(format='linux-document-domain/2',base_image_sha256=m.BASE_IMAGE,image_sha256=daemon.image_id,
        image_payload=m.payload(args['capsule']),prepare_manifest_sha256=m.digest((t/'preparation/manifest.json').read_bytes()))
    raw=m.canonical(args['domain']);(t/'domain.json').write_bytes(raw);args['reviewed']['domain_sha256']=m.digest(raw)
    return manifest


def register_final(args,module,daemon):
    """Synthetic trusted-caller registration after real v2 plan production."""
    from framework.lite.linux_quality_handoff import prepare_linux_recorder_plan
    m=module;t=m.T;plan=prepare_linux_recorder_plan(**args);raw=m.canonical(plan)
    (t/'plan.json').write_bytes(raw);plan_pin=m.digest(raw)
    trust=dict(format='quality-trust/1',runs={args['run_id']:dict(root=str(t),plan_sha256=plan_pin,
        collector_sha256=plan['collector_sha256'],wp_id=plan['wp_id'],wp_revision=plan['wp_revision'],subject=plan['subject'])})
    trust_raw=m.canonical(trust);(t/'trust.json').write_bytes(trust_raw)
    prep=json.loads((t/'preparation.json').read_bytes())
    reg=dict(format='linux-document-recorder-registration/1',run_id=args['run_id'],case_id=args['oracle']['tests'][0]['id'],
        prepare_manifest_sha256=args['domain']['prepare_manifest_sha256'],plan_sha256=plan_pin,
        **{k:args['reviewed'][k] for k in ('domain_sha256','oracle_sha256','review_sha256','controller_sha256','recorder_sha256')},
        trust_sha256=m.digest(trust_raw),created_at=daemon.utc(),expires_at=prep['expires_at'])
    raw=m.canonical(reg);(t/'final-registration.json').write_bytes(raw)
    return m.digest(raw),plan,trust


@unittest.skipUnless(os.environ.get('V4_TEST_LINUX_DOCUMENT_RECORDER')=='1',
                     'SOURCE only; exact isolated fake-daemon domain required')
class LinuxDocumentRecorderTests(unittest.TestCase):
    def setUp(self):
        from test_linux_quality_receipt import fixture
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name).resolve()
        self.args=fixture(self.root)
        Path(self.args['trusted_root']).rename(self.root/'T');Path(self.args['scratch_root']).rename(self.root/'C')
        self.args.update(trusted_root=str(self.root/'T'),scratch_root=str(self.root/'C'))
        context=fake_recorder(self.root);self.m,self.fake=context.__enter__()
        self.addCleanup(context.__exit__,None,None,None)
        self.pin=prepare_fixture(self.args,self.m,self.fake,run=False)

    def prepare(self):
        manifest=self.m.prepare(self.pin)
        self.args['domain'].update(format='linux-document-domain/2',base_image_sha256=self.m.BASE_IMAGE,
            image_sha256=self.fake.image_id,image_payload=self.m.payload(self.args['capsule']),
            prepare_manifest_sha256=self.m.digest((self.m.T/'preparation/manifest.json').read_bytes()))
        raw=self.m.canonical(self.args['domain']);(self.m.T/'domain.json').write_bytes(raw)
        self.args['reviewed']['domain_sha256']=self.m.digest(raw)
        return manifest

    def final(self):
        self.prepare();self.final_pin,plan,trust=register_final(self.args,self.m,self.fake)
        return self.final_pin

    def read(self,path):return json.loads((self.m.T/path).read_bytes())

    def change_registration(self,name,change):
        path=self.m.T/name;obj=json.loads(path.read_bytes());change(obj)
        raw=self.m.canonical(obj);path.write_bytes(raw);return self.m.digest(raw)

    def repin_manifest(self):
        directory=self.m.T/'preparation';manifest=json.loads((directory/'manifest.json').read_bytes())
        manifest['records']={p.name:self.m.digest(p.read_bytes()) for p in directory.iterdir() if p.name!='manifest.json'}
        raw=self.m.canonical(manifest);(directory/'manifest.json').write_bytes(raw);return self.m.digest(raw)

    def assert_unknown(self):
        self.assertEqual(self.read('record-operation.json')['state'],'unknown')
        case=self.args['oracle']['tests'][0]['id']
        self.assertFalse((self.m.T/'records'/case/'terminal.json').exists())

    def test_prepare_real_intent_and_fourteen_raw_steps(self):
        manifest=self.prepare();op=self.read('preparation/operation.json')
        self.assertEqual(op['state'],'complete');self.assertIsNone(op['pending_effect'])
        self.assertEqual(len(op['steps']),14);self.assertEqual(len(self.fake.calls),14)
        self.assertGreater(self.m.stamp(op['created_at']),self.m.stamp(self.read('preparation.json')['created_at']))
        for row in op['steps']:
            for stream in ('stdout','stderr'):
                raw=(self.m.T/'preparation'/('%02d.%s'%(row['index'],stream))).read_bytes()
                self.assertEqual(len(raw),row[stream+'_size']);self.assertEqual(self.m.digest(raw),row[stream+'_sha256'])
        self.assertIn('03.stdout',manifest['records']);self.assertIsNotNone(self.fake.seed)
        self.assertEqual(self.fake.seed['State']['Status'],'created')

    def test_image_contains_fixed_subject_and_placeholder_not_real_plan_or_receipts(self):
        self.prepare()
        self.assertEqual(set(self.fake.files),{'/T/plan.json','/T/subject/artifact.txt',
            '/T/subject/check.py','/T/subject/delivery-binding.json'})
        self.assertEqual(self.fake.files['/T/plan.json'],self.m.PLACEHOLDER)
        self.assertNotIn('plan_sha256',self.read('preparation/operation.json'))
        self.assertNotIn('v4.plan',self.fake.derived['Config']['Labels'])

    def test_wrong_external_pin_has_zero_daemon_effects(self):
        with self.assertRaises(ValueError):self.m.prepare('0'*64)
        self.assertFalse(self.fake.calls);self.assertFalse((self.m.T/'preparation').exists())

    def test_wrong_fixed_checker_even_repinned_manifest_is_refused(self):
        capsule=self.read('capsule.json');bad=b'print("unreviewed arbitrary code")\n'
        # Replace only this owned temporary fixture; its original file is read-only.
        checker=self.m.T/'subject/check.py';checker.unlink();checker.write_bytes(bad)
        capsule['capsule']['manifest']['check.py']['sha256']=self.m.digest(bad)
        capsule['capsule']['subject']['manifest_sha256']=self.m.digest(self.m.canonical(capsule['capsule']['manifest']))
        raw=self.m.canonical(capsule);(self.m.T/'capsule.json').write_bytes(raw)
        pin=self.change_registration('preparation.json',lambda r:r.update(capsule_sha256=self.m.digest(raw)))
        with self.assertRaises(ValueError):self.m.prepare(pin)
        self.assertFalse(self.fake.calls)

    def test_original_expiry_refuses_before_prepare_without_new_intent(self):
        self.fake.now=self.m.stamp(self.read('preparation.json')['expires_at'])
        with self.assertRaises(ValueError):self.m.prepare(self.pin)
        self.assertFalse(self.fake.calls);self.assertFalse((self.m.T/'preparation').exists())

    def test_persistence_failure_prevents_next_daemon_effect(self):
        with patch.object(self.m,'sync_dir',side_effect=OSError('synthetic fsync failure')):
            with self.assertRaises(OSError):self.m.prepare(self.pin)
        self.assertFalse(self.fake.calls)

    def test_unknown_create_seed_preserves_original_identity_and_refuses_reprepare(self):
        self.fake.fail_label='create-seed'
        with self.assertRaises(ValueError):self.m.prepare(self.pin)
        before=(self.m.T/'preparation/operation.json').read_bytes();count=len(self.fake.calls)
        self.assertEqual(json.loads(before)['state'],'unknown')
        self.assertFalse((self.m.T/'preparation/manifest.json').exists())
        with self.assertRaises(FileExistsError):self.m.prepare(self.pin)
        self.assertEqual((self.m.T/'preparation/operation.json').read_bytes(),before)
        self.assertEqual(len(self.fake.calls),count)

    def test_prepare_revalidation_rejects_empty_steps_even_after_explicit_repin(self):
        self.prepare();path=self.m.T/'preparation/operation.json';op=json.loads(path.read_bytes())
        op['steps']=[];path.write_bytes(self.m.canonical(op));pin=self.repin_manifest()
        with self.assertRaises(ValueError):self.m.prepared(pin)

    def test_prepare_revalidation_requires_original_raw_files(self):
        self.prepare();(self.m.T/'preparation/03.stdout').unlink();pin=self.repin_manifest()
        with self.assertRaises(ValueError):self.m.prepared(pin)

    def test_record_real_producer_original_raw_snapshots_and_final_operation_hash(self):
        self.final();terminal=self.m.record(self.final_pin);op=self.read('record-operation.json')
        self.assertEqual(op['state'],'complete');self.assertEqual(len(op['steps']),6)
        self.assertEqual(terminal['operation_sha256'],self.m.digest((self.m.T/'record-operation.json').read_bytes()))
        directory=self.m.T/'records'/self.args['oracle']['tests'][0]['id']
        for index,name in ((1,'created.json'),(3,'stopped.json')):
            raw=(directory/name).read_bytes()
            self.assertEqual(raw,(self.m.T/'record-logs'/('%02d.stdout'%index)).read_bytes())
            self.assertIsInstance(json.loads(raw),list)
        self.assertTrue(self.fake.removed)
        self.assertNotIn('accepted',terminal)

    def test_record_is_single_use_no_new_identity_after_complete(self):
        self.final();self.m.record(self.final_pin);before=(self.m.T/'record-operation.json').read_bytes();count=len(self.fake.calls)
        with self.assertRaises(ValueError):self.m.record(self.final_pin)
        self.assertEqual(len(self.fake.calls),count);self.assertEqual((self.m.T/'record-operation.json').read_bytes(),before)

    def test_final_registration_cannot_extend_original_window(self):
        self.final();pin=self.change_registration('final-registration.json',lambda r:r.update(
            expires_at=datetime.fromtimestamp(self.fake.now+900,timezone.utc).isoformat()))
        count=len(self.fake.calls)
        with self.assertRaises(ValueError):self.m.record(pin)
        self.assertEqual(len(self.fake.calls),count);self.assertFalse((self.m.T/'record-operation.json').exists())

    def test_unknown_attach_preserved_despite_known_container_cleanup(self):
        self.final();self.fake.fail_label='start-case'
        with self.assertRaises(ValueError):self.m.record(self.final_pin)
        self.assert_unknown();self.assertTrue(self.fake.removed)
        self.assertEqual(sum(c['label']=='start-case' for c in self.fake.calls),1)
        count=len(self.fake.calls)
        with self.assertRaises(ValueError):self.m.record(self.final_pin)
        self.assertEqual(len(self.fake.calls),count)

    def test_unknown_case_create_only_reconciles_original_name_no_second_create(self):
        self.final();self.fake.fail_label='create-case'
        with self.assertRaises(ValueError):self.m.record(self.final_pin)
        self.assert_unknown()
        labels=[row['label'] for row in self.fake.calls[14:]]
        self.assertEqual(labels,['create-case','unknown-create-readonly'])
        self.assertFalse(any(row['argv'][5]=='rm' for row in self.fake.calls))

    def test_attach_completion_after_original_expiry_is_unknown(self):
        self.final();self.fake.expire_label='start-case'
        with self.assertRaises(ValueError):self.m.record(self.final_pin)
        self.assert_unknown();self.assertTrue(self.fake.removed)
        start=next(row for row in self.fake.calls if row['label']=='start-case')
        self.assertEqual(start['absolute'],self.m.stamp(self.read('preparation.json')['expires_at']))

    def test_capture_truncation_cannot_produce_terminal_even_with_cleanup(self):
        self.final();self.fake.stdout=b'x'*(1024*1024+1)
        with self.assertRaises(ValueError):self.m.record(self.final_pin)
        self.assert_unknown();self.assertTrue(self.fake.removed)
        self.assertEqual((self.m.T/'record-logs/02.stdout').stat().st_size,1024*1024)

    def test_cleanup_failure_keeps_unknown_and_no_terminal(self):
        self.final();self.fake.fail_label='remove-case'
        with self.assertRaises(ValueError):self.m.record(self.final_pin)
        self.assert_unknown()
        # Later owned cleanup may be attempted; none may erase the original failure.
        self.assertEqual(self.read('record-operation.json')['steps'][4]['state'],'unknown')

    def test_nonzero_checker_exit_is_complete_observation_not_acceptance(self):
        self.final();self.fake.exit_code=2;self.fake.stdout=b'wrong synthetic output\n'
        result=self.m.record(self.final_pin)
        self.assertEqual(result['exit_code'],2);self.assertEqual(result['state'],'complete')
        self.assertNotIn('passed',result);self.assertNotIn('engineering_accepted',result)
        self.assertEqual(self.read('records/'+self.args['oracle']['tests'][0]['id']+'/cleanup.json')['attach_exit_code'],2)

    def test_capture_eof_wait_uses_original_expiry_and_late_exit_stays_unknown(self):
        from types import SimpleNamespace
        class Stream:
            def __init__(self,number):self.number=number
            def fileno(self):return self.number
            def close(self):pass
        class Selector:
            def __init__(self):self.mapping={}
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def register(self,stream,events,name):self.mapping[stream]=name
            def unregister(self,stream):self.mapping.pop(stream)
            def get_map(self):return self.mapping
            def select(self,timeout):
                return [(SimpleNamespace(data=name,fd=stream.fileno(),fileobj=stream),None)
                    for stream,name in list(self.mapping.items())]
        clock=[0.0];waits=[]
        process=SimpleNamespace(stdin=Stream(10),stdout=Stream(11),stderr=Stream(12),pid=999)
        def wait(timeout):
            waits.append(timeout);clock[0]=.6;self.fake.now+=.6;return 0
        process.wait=wait;process.poll=lambda:0
        with patch.object(self.m.subprocess,'Popen',return_value=process), \
             patch.object(self.m.selectors,'DefaultSelector',Selector),patch.object(self.m.os,'set_blocking'), \
             patch.object(self.m.os,'read',return_value=b''),patch.object(self.m.time,'monotonic',lambda:clock[0]):
            out,err,code,eof,error=self.fake.original_capture(['fixed-fake-command'],b'',30,1024,False,self.fake.now+.5)
        self.assertEqual(len(waits),1);self.assertLessEqual(waits[0],.5)
        self.assertTrue(all(eof.values()));self.assertEqual(code,0);self.assertIsNotNone(error)

    def test_owner_stop_blocks_new_effect_but_cleanup_is_still_allowed(self):
        self.final();self.m.STOP[0]=True
        with self.assertRaises(ValueError):self.m.record(self.final_pin)
        self.assert_unknown()
        self.assertFalse(any(call['label']=='create-case' for call in self.fake.calls))
        self.assertTrue(all(call['cleanup'] for call in self.fake.calls[14:]))
