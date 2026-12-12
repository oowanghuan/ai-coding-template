"""Prepared SOURCE-only receipt/Gate contracts; synthetic records, not OS evidence.

The fixture below will create owned temporary Git capsules and explicitly fake
external recorder files only inside a separately reviewed test domain. It never
runs a checker, controller, recorder, provider or collector execution callback.
Its self-generated trust pins are test inputs, not authentic approvals. A passing
synthetic Gate decision does not admit Linux execution or accept engineering work.
"""
import copy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from framework.lite.linux_quality_capsule import make_linux_document_subject
from framework.lite.linux_quality_handoff import prepare_linux_quality_plan
from framework.lite.quality_handoff import prepare_quality_plan
from framework.quality import collector as darwin
from framework.quality import linux_receipt_collector
from framework.quality import gate as gate_module
from framework.quality.gate import verify_bundle

ROOT = Path(__file__).resolve().parents[2]
# Independent specification: never copied from the artifact or its output log.
EXPECTED = b'The document identifies an explicit finite verification boundary.\n'
WRONG = b'This output does not meet the independent document specification.\n'
RUN = 'synthetic-linux-quality'
CASE = 'document-independent-oracle'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode()


def captured(content):
    binding = dict(format='worker-delivery-binding/1', wp_id='WP-DOC-linux-receipt', wp_revision=7,
        assignment_id='assignment-original', worker_id='synthetic-document-worker',
        workspace_id='workspace-original', epoch=1, token=1, path='docs/introduction.md',
        artifact_sha256=darwin.digest(content), baseline_sha='a' * 40, authority_sha256='b' * 64,
        submit_operation_id='original-document-submit', submit_revision=12,
        provenance='synthetic_fixture', scope='document-artifact')
    return dict(delivery_bytes=content, binding=binding, authority_sha256='b' * 64)


def fixture(root, content=EXPECTED):
    trusted = root / 'trusted'; trusted.mkdir()
    scratch = root / 'scratch'; scratch.mkdir()
    capsule = make_linux_document_subject(trusted, root / 'git-capsule', captured(content))
    collector = (ROOT / 'framework/quality/linux_receipt_collector.py').read_bytes()
    shared_contract = (ROOT / 'framework/quality/linux_contract.py').read_bytes()
    controller = b'# SYNTHETIC TEST FIXTURE, never executed; not an admitted controller\n'
    recorder = b'# SYNTHETIC TEST FIXTURE, never executed; not an observed recorder\n'
    review = canonical(dict(format='synthetic-review-input/1', runtime_executed=False,
                            authentic_approval=False))
    for name, raw in [('collector.py', collector), ('linux_contract.py', shared_contract), ('controller.py', controller),
                      ('recorder.py', recorder), ('review.json', review)]:
        (trusted / name).write_bytes(raw)
    oracle = dict(format='document-acceptance-oracle/1', wp_id='WP-DOC-linux-receipt', wp_revision=7,
        criteria_ref='synthetic-independent-spec:finite-verification-document', tests=[dict(
        id=CASE, required=True, input='', expected_exit=0,
        expected_stdout_sha256=darwin.digest(EXPECTED), timeout_seconds=5, skip_reason=None)])
    domain = dict(format='linux-document-domain/1', profile='linux-fixed-document-checker/1',
        image_sha256='c' * 64, python_sha256='d' * 64, python_version='synthetic-python-version',
        controller_sha256=darwin.digest(controller), recorder_sha256=darwin.digest(recorder),
        review_sha256=darwin.digest(review), contract_sha256=darwin.digest(shared_contract), container_subject_root='/T/subject',
        container_plan='/T/plan.json', container_scratch_root='/C')
    for name, value in [('oracle.json', oracle), ('domain.json', domain), ('capsule.json', capsule)]:
        (trusted / name).write_bytes(canonical(value))
    reviewed = dict(binding_sha256=darwin.digest((trusted / 'subject/delivery-binding.json').read_bytes()),
        capsule_sha256=darwin.digest(canonical(capsule)), oracle_sha256=darwin.digest(canonical(oracle)),
        collector_sha256=darwin.digest(collector), domain_sha256=darwin.digest(canonical(domain)),
        controller_sha256=darwin.digest(controller), recorder_sha256=darwin.digest(recorder),
        review_sha256=darwin.digest(review))
    return dict(trusted_root=str(trusted), scratch_root=str(scratch), run_id=RUN,
        capsule=capsule, oracle=oracle, reviewed=reviewed, python_version=domain['python_version'], domain=domain)


@unittest.skipUnless(os.environ.get('V4_TEST_LINUX_QUALITY_RECEIPT') == '1',
                     'prepared only; exact isolated test domain required, selector is not admission')
class LinuxQualityReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.args = fixture(self.root)
        self.trusted = Path(self.args['trusted_root'])
        self.trust_path = self.root / 'synthetic-trust.json'

    def prepare(self, **changes):
        return prepare_linux_quality_plan(**dict(self.args, **changes))

    def new_fixture(self, name, content=EXPECTED):
        """Separate owned unit subcase, never retry/repair an unknown operation."""
        directory = self.root / name; directory.mkdir()
        self.args = fixture(directory, content); self.trusted = Path(self.args['trusted_root'])
        self.trust_path = directory / 'synthetic-trust.json'

    def register_plan(self):
        self.plan = self.prepare(); self.plan_raw = canonical(self.plan)
        (self.trusted / 'plan.json').write_bytes(self.plan_raw)
        self.plan_pin = darwin.digest(self.plan_raw)
        # Test-only operator input, never represented as actual protected trust.
        self.trust = dict(format='quality-trust/1', runs={RUN:dict(root=str(self.trusted),
            plan_sha256=self.plan_pin, collector_sha256=self.plan['collector_sha256'],
            wp_id=self.plan['wp_id'], wp_revision=self.plan['wp_revision'], subject=self.plan['subject'])})
        raw = canonical(self.trust); self.trust_path.write_bytes(raw); self.trust_pin = darwin.digest(raw)

    def gate(self):
        return verify_bundle(self.trust_path, self.trust_pin, RUN)

    def collect(self):
        return linux_receipt_collector.collect(self.trusted / 'plan.json', self.plan_pin)

    def repin(self, name, value):
        """Explicit fixture operator change, never a production approval flow."""
        self.args[name] = value
        raw = canonical(value); (self.trusted / (name + '.json')).write_bytes(raw)
        self.args['reviewed'][name + '_sha256'] = darwin.digest(raw)

    def records(self, stdout=EXPECTED, stderr=b'', exit_code=0):
        """Write a clearly synthetic external recorder transcript; no effects.

        Every runtime value is a fixture assertion, not an actual Docker inspect.
        Expected stdout remains the separate oracle's literal specification.
        """
        records = self.trusted / 'records'; records.mkdir()
        runtime = dict(format='linux-quality-runtime/1', **{key:self.args['domain'][key] for key in
            ('image_sha256','python_sha256','python_version','controller_sha256','recorder_sha256')})
        runtime_raw = canonical(runtime); (records / 'runtime.json').write_bytes(runtime_raw)
        run_intent = dict(format='linux-quality-run-intent/1', run_id=RUN, plan_sha256=self.plan_pin,
            domain_sha256=self.args['reviewed']['domain_sha256'], controller_sha256=self.args['reviewed']['controller_sha256'],
            recorder_sha256=self.args['reviewed']['recorder_sha256'], runtime_sha256=darwin.digest(runtime_raw),
            created_at='2026-12-07T00:00:00Z')
        (records / 'run-intent.json').write_bytes(canonical(run_intent))
        for index, test in enumerate(self.plan['tests']):
            identity = test['id']; directory = records / identity; directory.mkdir()
            name = 'v4-quality-' + darwin.digest((self.plan_pin + ':' + identity).encode())[:32]
            def at(offset):
                return (datetime(2026,12,7,tzinfo=timezone.utc)+timedelta(seconds=index*3+offset)).isoformat().replace('+00:00','Z')
            intent = dict(format='linux-quality-case-intent/1', run_id=RUN, case_id=identity,
                operation_id=RUN + ':' + identity, plan_sha256=self.plan_pin,
                domain_sha256=self.args['reviewed']['domain_sha256'], recorder_sha256=self.args['reviewed']['recorder_sha256'],
                container_name=name, command=['/usr/bin/python3','-I','-B','-S','/T/subject/check.py'],
                cwd='/C/' + identity, input_sha256=darwin.digest(test['input'].encode()),
                created_at=at(1))
            intent_raw = canonical(intent); (directory / 'intent.json').write_bytes(intent_raw)
            started, finished = at(2), at(3)
            cid = format(index + 1, '064x')
            environment = dict(PATH='/usr/bin:/bin', HOME='/C/' + identity, TMPDIR='/C/' + identity,
                LANG='C.UTF-8', LC_ALL='C.UTF-8', HOSTNAME='v4-quality-case',
                PLAYWRIGHT_BROWSERS_PATH='/ms-playwright', PYTHONUNBUFFERED='1',
                PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
            boundary = dict(Id=cid, Name='/' + name, Image='sha256:' + self.args['domain']['image_sha256'],
                Config=dict(Labels={'v4.run':RUN,'v4.case':identity,'v4.plan':self.plan_pin,
                    'v4.recorder':self.args['reviewed']['recorder_sha256']}, User='65534:65534',
                    Hostname='v4-quality-case', Entrypoint=['/usr/bin/python3'],
                    Cmd=['-I','-B','-S','/T/subject/check.py'], WorkingDir='/C/' + identity,
                    OpenStdin=True, Tty=False, Volumes=None,
                    Env=[key + '=' + value for key,value in environment.items()]),
                HostConfig=dict(NetworkMode='none', ReadonlyRootfs=True, Privileged=False, PidMode='',
                    IpcMode='private', CapAdd=None, CapDrop=['ALL'], SecurityOpt=['no-new-privileges:true'],
                    PidsLimit=32, Memory=268435456, MemorySwap=268435456, NanoCpus=1000000000,
                    ShmSize=16777216, PortBindings={}, Binds=None, VolumesFrom=None, Devices=[], DeviceRequests=None,
                    Tmpfs={'/C/' + identity:'rw,noexec,nosuid,nodev,size=16m,mode=700,uid=65534,gid=65534'},
                    LogConfig={'Type':'none','Config':{}}, RestartPolicy={'Name':'no','MaximumRetryCount':0}),
                Mounts=[], State=dict(Running=True,Status='running',Pid=101 + index,Dead=False,
                    Restarting=False,OOMKilled=False,StartedAt=started))
            stopped = copy.deepcopy(boundary)
            stopped['State'].update(Running=False,Status='exited',Pid=0,FinishedAt=finished,ExitCode=exit_code)
            boundary_raw, stopped_raw = canonical(boundary), canonical(stopped)
            (directory / 'boundary.json').write_bytes(boundary_raw)
            (directory / 'stopped.json').write_bytes(stopped_raw)
            cleanup = dict(format='linux-quality-case-cleanup/1', intent_sha256=darwin.digest(intent_raw),
                cid=cid, stopped_sha256=darwin.digest(stopped_raw), recorder_sha256=self.args['reviewed']['recorder_sha256'],
                state='complete',attach_exit_code=exit_code,stdout_eof=True,stderr_eof=True,
                remove_command=['rm',cid],remove_exit_code=0,remove_stdout=cid+'\n',remove_stderr='',
                absent_command=['inspect',cid],absent_exit_code=1,absent_stdout='[]\n',
                absent_stderr='Error: No such object: '+cid+'\n')
            cleanup_raw=canonical(cleanup);(directory/'cleanup.json').write_bytes(cleanup_raw)
            (directory / 'stdout').write_bytes(stdout); (directory / 'stderr').write_bytes(stderr)
            terminal = dict(format='linux-quality-case-terminal/1', intent_sha256=darwin.digest(intent_raw),
                state='complete',cid=cid,container_name=name,started_at=started,finished_at=finished,
                exit_code=exit_code,timed_out=False,output_limit_exceeded=False,
                boundary_sha256=darwin.digest(boundary_raw),stopped_sha256=darwin.digest(stopped_raw),cleanup_sha256=darwin.digest(cleanup_raw),
                stdout_sha256=darwin.digest(stdout),stdout_size=len(stdout),stderr_sha256=darwin.digest(stderr),
                stderr_size=len(stderr))
            (directory / 'terminal.json').write_bytes(canonical(terminal))

    def rewrite_record(self, name, change, repin=True, case=CASE):
        """Mutate synthetic original bytes, optionally update only dependent pins."""
        directory = self.trusted / 'records' / case
        path = directory / name; value = json.loads(path.read_bytes()); change(value)
        raw = canonical(value); path.write_bytes(raw)
        if repin and name in ('intent.json','boundary.json','stopped.json','cleanup.json'):
            terminal_path = directory / 'terminal.json'; terminal = json.loads(terminal_path.read_bytes())
            terminal[name[:-5] + '_sha256'] = darwin.digest(raw)
            if name in ('intent.json','stopped.json'):
                cleanup_path=directory/'cleanup.json';cleanup=json.loads(cleanup_path.read_bytes())
                cleanup[name[:-5]+'_sha256']=darwin.digest(raw)
                cleanup_raw=canonical(cleanup);cleanup_path.write_bytes(cleanup_raw)
                terminal['cleanup_sha256']=darwin.digest(cleanup_raw)
            terminal_path.write_bytes(canonical(terminal))

    def assert_collection_refused(self):
        with self.assertRaises((ValueError,OSError)): self.collect()
        self.assertFalse((self.trusted / 'evidence.json').exists())

    def test_complete_synthetic_receipt_reaches_real_gate_without_spawning_or_acceptance(self):
        self.register_plan(); self.records()
        before = {str(p):p.read_bytes() for p in (self.trusted / 'records').rglob('*') if p.is_file()}
        with patch('subprocess.Popen', side_effect=AssertionError('receipt aggregation must not spawn')) as spawn,\
                patch('os.system', side_effect=AssertionError('no shell')) as shell:
            self.collect(); result = self.gate()
        spawn.assert_not_called(); shell.assert_not_called()
        self.assertEqual(result['status'], 'passed', result)
        evidence = json.loads((self.trusted / 'evidence.json').read_bytes())
        self.assertEqual(evidence['format'], 'linux-document-quality-evidence/1')
        self.assertEqual(evidence['counts'], dict(passed=1,failed=0,skipped=0,not_run=0))
        case=evidence['cases'][0]
        self.assertEqual(case['operation_id'],RUN+':'+CASE)
        self.assertEqual(case['container_id'],format(1,'064x'))
        self.assertNotIn('pid',case);self.assertNotIn('policy_sha256',case)
        for filename in ('intent','terminal','boundary','stopped','cleanup'):
            self.assertEqual(case[filename+'_sha256'],darwin.digest((self.trusted/'records'/CASE/(filename+'.json')).read_bytes()))
        self.assertEqual(evidence['linux_document']['run_intent_sha256'],
                         darwin.digest((self.trusted/'records/run-intent.json').read_bytes()))
        self.assertEqual(before, {str(p):p.read_bytes() for p in (self.trusted / 'records').rglob('*') if p.is_file()})
        for obj in (evidence,result):
            self.assertNotIn('accepted', obj); self.assertNotIn('signature', obj)
        self.assertEqual(self.gate(), result)

    def test_independent_oracle_mismatch_is_failed_not_passed_or_unverifiable(self):
        # Both delivered bytes and observed output are WRONG. The independent
        # expectation stays EXPECTED, never derived from either wrong artifact.
        self.new_fixture('wrong-delivery', content=WRONG)
        self.register_plan(); self.records(stdout=WRONG)
        self.collect(); result = self.gate()
        self.assertEqual(result['status'], 'failed', result)
        evidence = json.loads((self.trusted / 'evidence.json').read_bytes())
        self.assertEqual(evidence['cases'][0]['status'], 'failed')
        self.assertEqual(evidence['cases'][0]['expected_stdout_sha256'], darwin.digest(EXPECTED))

    def test_nonzero_observed_exit_with_confirmed_stop_is_failed(self):
        self.register_plan(); self.records(exit_code=2)
        self.collect(); result = self.gate()
        self.assertEqual(result['status'], 'failed', result)

    def test_wrong_plan_pin_cannot_start_aggregation(self):
        self.register_plan(); self.records()
        with self.assertRaises(ValueError): linux_receipt_collector.collect(self.trusted/'plan.json','0'*64)
        self.assertFalse((self.trusted / 'evidence.json').exists())

    def test_missing_terminal_preserves_unknown_aggregation_and_never_retries(self):
        self.register_plan(); self.records()
        terminal = self.trusted / 'records' / CASE / 'terminal.json'; saved = terminal.read_bytes(); terminal.unlink()
        self.assert_collection_refused()
        intent = self.trusted / 'aggregation-intent.json'
        self.assertTrue(intent.is_file()); original = intent.read_bytes()
        terminal.write_bytes(saved)
        self.assert_collection_refused()
        self.assertEqual(intent.read_bytes(), original)

    def test_completed_aggregation_cannot_overwrite_original_receipt(self):
        self.register_plan(); self.records(); self.collect()
        evidence = (self.trusted / 'evidence.json').read_bytes()
        intent = (self.trusted / 'aggregation-intent.json').read_bytes()
        with self.assertRaises((ValueError,OSError)): self.collect()
        self.assertEqual((self.trusted/'evidence.json').read_bytes(), evidence)
        self.assertEqual((self.trusted/'aggregation-intent.json').read_bytes(), intent)

    def test_unknown_terminal_and_failed_output_collection_are_not_complete(self):
        for field,value in [('state','unknown'),('timed_out',True),('output_limit_exceeded',True),('exit_code',None)]:
            with self.subTest(field=field):
                other = self.root / ('variant-' + field); other.mkdir()
                self.args = fixture(other); self.trusted = Path(self.args['trusted_root']); self.trust_path = other/'trust.json'
                self.register_plan(); self.records()
                self.rewrite_record('terminal.json', lambda row:row.update({field:value}))
                self.assert_collection_refused()

    def test_case_identity_operation_command_and_host_path_substitution_rejected(self):
        changes = [('run_id','other-run'),('case_id','other-case'),('operation_id','retry-under-new-id'),
                   ('plan_sha256','0'*64),('domain_sha256','0'*64),('recorder_sha256','0'*64),
                   ('input_sha256','0'*64),('container_name','unowned-container'),
                   ('command',['/usr/bin/python3','-I','-B','-S',str(self.trusted/'subject/check.py')]),
                   ('cwd',str(Path(self.args['scratch_root'])/CASE))]
        for index,(field,value) in enumerate(changes):
            with self.subTest(field=field):
                self.new_fixture('identity-' + str(index)); self.register_plan(); self.records()
                self.rewrite_record('intent.json', lambda row:row.update({field:value}))
                self.assert_collection_refused()

    def test_runtime_domain_recorder_and_original_run_pin_mismatch_refused(self):
        variants = [('runtime.json','image_sha256'),('runtime.json','python_sha256'),
                    ('runtime.json','recorder_sha256'),('runtime.json','controller_sha256'),
                    ('run-intent.json','run_id'),('run-intent.json','plan_sha256'),
                    ('run-intent.json','domain_sha256'),('run-intent.json','runtime_sha256')]
        for index,(name,field) in enumerate(variants):
            with self.subTest(file=name,field=field):
                self.new_fixture('runtime-' + str(index)); self.register_plan(); self.records()
                path = self.trusted/'records'/name; value = json.loads(path.read_bytes())
                value[field] = 'wrong-run' if field=='run_id' else '0'*64; raw = canonical(value); path.write_bytes(raw)
                if name=='runtime.json':
                    run = self.trusted/'records/run-intent.json'; row=json.loads(run.read_bytes())
                    row['runtime_sha256']=darwin.digest(raw);run.write_bytes(canonical(row))
                self.assert_collection_refused()

    def test_boundary_host_access_or_privilege_drift_refused_even_with_updated_hash(self):
        variants = [('NetworkMode','host'),('ReadonlyRootfs',False),('Privileged',True),
                    ('PidMode','host'),('CapAdd',['SYS_ADMIN']),('SecurityOpt',['seccomp=unconfined']),
                    ('PidsLimit',256),('Memory',536870912),('Binds',['/tmp:/C']),
                    ('PortBindings',{'80/tcp':[{'HostPort':'8080'}]})]
        for index,(field,value) in enumerate(variants):
            with self.subTest(field=field):
                self.new_fixture('boundary-' + str(index)); self.register_plan(); self.records()
                self.rewrite_record('boundary.json', lambda row:row['HostConfig'].update({field:value}))
                self.assert_collection_refused()

    def test_boundary_identity_and_environment_not_asserted_by_trusted_flag(self):
        mutations = [lambda row:row.update(Id='f'*64),
            lambda row:row.update(Image='sha256:'+'e'*64),
            lambda row:row['Config'].update(User='0:0'),
            lambda row:row['Config']['Env'].append('GITHUB_TOKEN=SYNTHETIC_FORBIDDEN'),
            lambda row:row['Config']['Labels'].update({'v4.recorder':'0'*64}),
            lambda row:row.update(Mounts=[{'Source':'/host','Destination':'/T'}])]
        for index,change in enumerate(mutations):
            with self.subTest(index=index):
                self.new_fixture('identity-boundary-' + str(index)); self.register_plan(); self.records()
                self.rewrite_record('boundary.json', change)
                self.assert_collection_refused()

    def test_no_stopped_object_running_oom_or_wrong_original_cid_refused(self):
        variants = [('missing',None),('Running',True),('Pid',101),('OOMKilled',True),
                    ('ExitCode',9),('FinishedAt','2026-12-07T00:00:01Z'),('cid','f'*64)]
        for index,(field,value) in enumerate(variants):
            with self.subTest(field=field):
                self.new_fixture('stopped-' + str(index)); self.register_plan(); self.records()
                if field=='missing': (self.trusted/'records'/CASE/'stopped.json').unlink()
                elif field=='cid': self.rewrite_record('stopped.json',lambda row:row.update(Id=value))
                else: self.rewrite_record('stopped.json',lambda row:row['State'].update({field:value}))
                self.assert_collection_refused()

    def test_missing_unknown_or_unfinished_stream_cleanup_is_not_stopped_evidence(self):
        variants=[('missing',None),('state','unknown'),('stdout_eof',False),('stderr_eof',False),('attach_exit_code',9),
                  ('cid','f'*64),('recorder_sha256','0'*64),('stopped_sha256','0'*64),('intent_sha256','0'*64),
                  ('remove_command',['rm','different-container']),('remove_exit_code',1),('remove_stdout','wrong-cid\n'),
                  ('absent_command',['inspect','different-container']),('absent_exit_code',0),
                  ('absent_stdout','[{"State":{"Running":true}}]\n'),('absent_stderr','not the original absence observation')]
        for index,(field,value) in enumerate(variants):
            with self.subTest(field=field):
                self.new_fixture('cleanup-'+str(index));self.register_plan();self.records()
                if field=='missing':(self.trusted/'records'/CASE/'cleanup.json').unlink()
                else:self.rewrite_record('cleanup.json',lambda row:row.update({field:value}))
                self.assert_collection_refused()

    def test_raw_log_hash_length_truncation_and_cross_channel_change_refused(self):
        variants = ['stdout_bytes','stdout_sha256','stdout_size','stderr_bytes','boundary_sha256','intent_sha256']
        for index,field in enumerate(variants):
            with self.subTest(field=field):
                self.new_fixture('logs-' + str(index)); self.register_plan(); self.records()
                if field=='stdout_bytes': (self.trusted/'records'/CASE/'stdout').write_bytes(EXPECTED[:-1])
                elif field=='stderr_bytes': (self.trusted/'records'/CASE/'stderr').write_bytes(EXPECTED)
                else: self.rewrite_record('terminal.json',lambda row:row.update({field:0 if field=='stdout_size' else '0'*64}))
                self.assert_collection_refused()

    def test_missing_duplicate_conflicting_and_unknown_record_files_refused(self):
        variants = ['missing_case','extra_case','duplicate_terminal','conflicting_intent','duplicate_json']
        for index,kind in enumerate(variants):
            with self.subTest(kind=kind):
                self.new_fixture('records-' + str(index)); self.register_plan(); self.records()
                directory=self.trusted/'records'/CASE
                if kind=='missing_case': directory.rename(self.root/('removed-case-'+str(index)))
                elif kind=='extra_case': (self.trusted/'records/other-case').mkdir()
                elif kind=='duplicate_terminal': (directory/'terminal-copy.json').write_bytes((directory/'terminal.json').read_bytes())
                elif kind=='conflicting_intent': (directory/'retry-intent.json').write_bytes(b'{"operation_id":"replacement"}')
                else:
                    path=directory/'terminal.json';raw=path.read_bytes();path.write_bytes(b'{"state":"unknown",'+raw[1:])
                self.assert_collection_refused()

    def test_case_receipts_cannot_be_transplanted_between_two_registered_cases(self):
        oracle=copy.deepcopy(self.args['oracle'])
        oracle['tests'].append(dict(oracle['tests'][0],id='second-independent-check'))
        self.repin('oracle',oracle);self.register_plan();self.records()
        original=self.trusted/'records'/CASE;other=self.trusted/'records/second-independent-check'
        for path in original.iterdir(): (other/path.name).write_bytes(path.read_bytes())
        self.assert_collection_refused()

    def test_two_sequential_original_cases_have_distinct_identities_and_pass_gate(self):
        oracle=copy.deepcopy(self.args['oracle'])
        oracle['tests'].append(dict(oracle['tests'][0],id='second-independent-check'))
        self.repin('oracle',oracle);self.register_plan();self.records();self.collect()
        result=self.gate();self.assertEqual(result['status'],'passed',result)
        evidence=json.loads((self.trusted/'evidence.json').read_bytes())
        self.assertEqual(evidence['counts'],dict(passed=2,failed=0,skipped=0,not_run=0))
        first,second=evidence['cases']
        self.assertNotEqual(first['container_id'],second['container_id'])
        self.assertNotEqual(first['operation_id'],second['operation_id'])
        self.assertLess(first['finished_at'],second['started_at'])

    def test_links_and_hardlinks_in_original_records_refused(self):
        for index,hard in enumerate((False,True)):
            with self.subTest(hardlink=hard):
                self.new_fixture('links-'+str(index));self.register_plan();self.records()
                path=self.trusted/'records'/CASE/'stdout';outside=self.root/('outside-'+str(index))
                path.rename(outside)
                if hard: os.link(outside,path)
                else: path.symlink_to(outside)
                self.assert_collection_refused()

    def test_gate_rechecks_original_records_instead_of_trusting_aggregated_summary(self):
        self.register_plan();self.records();self.collect()
        original=(self.trusted/'evidence.json').read_bytes()
        self.rewrite_record('terminal.json',lambda row:row.update(state='unknown'))
        result=self.gate();self.assertEqual(result['status'],'unverifiable',result)
        self.assertEqual((self.trusted/'evidence.json').read_bytes(),original)

    def test_gate_detects_forged_outcome_and_cannot_accept_linux_as_darwin(self):
        self.register_plan();self.records(stdout=WRONG);self.collect()
        path=self.trusted/'evidence.json';evidence=json.loads(path.read_bytes())
        evidence['cases'][0]['status']='passed';evidence['counts']=dict(passed=1,failed=0,skipped=0,not_run=0)
        path.write_bytes(canonical(evidence))
        result=self.gate();self.assertEqual(result['status'],'unverifiable',result)
        evidence['format']='quality-evidence/1';evidence['environment'].update(platform='darwin',sandbox='macos-seatbelt')
        path.write_bytes(canonical(evidence))
        result=self.gate();self.assertEqual(result['status'],'unverifiable',result)

    def test_candidate_trust_file_and_own_pin_cannot_replace_external_gate_pin(self):
        self.register_plan();self.records();self.collect()
        forged=copy.deepcopy(self.trust);forged['runs'][RUN]['wp_revision']=99
        raw=canonical(forged);self.trust_path.write_bytes(raw)
        (self.root/'self-reported-trust-pin.txt').write_text(darwin.digest(raw))
        result=self.gate();self.assertEqual(result['status'],'unverifiable',result)

    def test_registered_nonobject_plan_returns_unverifiable_without_attribute_error(self):
        self.register_plan()
        for value in (['not-a-plan'],None,'not-a-plan'):
            with self.subTest(value=value):
                raw=canonical(value);(self.trusted/'plan.json').write_bytes(raw)
                # Intentionally register these precise bytes in test-only trust:
                # a stale original pin would reject too early to test this guard.
                self.trust['runs'][RUN]['plan_sha256']=darwin.digest(raw)
                trust_raw=canonical(self.trust);self.trust_path.write_bytes(trust_raw)
                self.trust_pin=darwin.digest(trust_raw)
                result=self.gate()
                self.assertEqual(result['status'],'unverifiable',result)
                self.assertEqual(result['plan_sha256'],darwin.digest(raw))
                self.assertTrue(any(reason.startswith('schema:plan:') for reason in result['reasons']),result)
                self.assertFalse(any('registered-hash-mismatch' in reason for reason in result['reasons']),result)

    def test_gate_rejects_actual_trust_plan_evidence_or_aggregation_change_during_read(self):
        original_read=gate_module.read_bytes
        for index,name in enumerate(('trust','plan.json','evidence.json','aggregation-intent.json')):
            with self.subTest(target=name):
                self.new_fixture('during-read-'+str(index));self.register_plan();self.records();self.collect()
                baseline=self.gate();self.assertEqual(baseline['status'],'passed',baseline)
                target=self.trust_path if name=='trust' else self.trusted/name
                before=target.read_bytes();changed=[]
                def read_then_change(path,*args,**kwargs):
                    data=original_read(path,*args,**kwargs)
                    if Path(path)==self.trusted/'aggregation-intent.json' and not changed:
                        # The originals were read and structurally validated.
                        # Change actual bytes, not the returned decision/result.
                        target.write_bytes(before+b'\n');changed.append(True)
                    return data
                with patch.object(gate_module,'read_bytes',side_effect=read_then_change):result=self.gate()
                self.assertEqual(changed,[True]);self.assertNotEqual(target.read_bytes(),before)
                self.assertEqual(result['status'],'unverifiable',result)
                self.assertIn('linux-receipt:bundle-changed-during-verification',result['reasons'])

    def test_plan_preserves_original_binding_and_independent_expected_output(self):
        before = copy.deepcopy(self.args)
        files = {str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        plan = self.prepare()
        self.assertEqual(self.args, before)
        self.assertEqual(plan['format'], 'linux-document-quality-plan/1')
        self.assertEqual(plan['environment']['platform'], 'linux')
        self.assertEqual(plan['environment']['sandbox'], 'linux-fixed-document-container/1')
        self.assertEqual(plan['subject'], self.args['capsule']['capsule']['subject'])
        self.assertEqual(plan['tests'], self.args['oracle']['tests'])
        self.assertEqual(plan['tests'][0]['expected_stdout_sha256'], darwin.digest(EXPECTED))
        self.assertEqual(plan['linux_document']['record_root'], str(self.trusted / 'records'))
        self.assertEqual(files, {str(p):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
        self.assertNotIn('accepted', plan); self.assertNotIn('signature', plan)
        self.args['oracle']['tests'][0]['input'] = 'caller changed after return'
        self.assertEqual(plan['tests'][0]['input'], '')

    def test_every_external_pin_and_original_oracle_identity_is_required(self):
        for field in self.args['reviewed']:
            pins = dict(self.args['reviewed'], **{field:'0' * 64})
            with self.subTest(pin=field), self.assertRaises(ValueError): self.prepare(reviewed=pins)
        for field, value in [('wp_id','WP-other'), ('wp_revision',8), ('wp_revision',True)]:
            original = copy.deepcopy(self.args)
            oracle = dict(self.args['oracle'], **{field:value})
            self.repin('oracle', oracle)
            with self.subTest(field=field), self.assertRaises(ValueError): self.prepare()
            self.args = original; (self.trusted / 'oracle.json').write_bytes(canonical(original['oracle']))

    def test_changed_oracle_and_untrusted_self_asserted_flags_do_not_supply_review(self):
        changed = copy.deepcopy(self.args['oracle'])
        changed['tests'][0]['expected_stdout_sha256'] = darwin.digest(WRONG)
        with self.assertRaises(ValueError): self.prepare(oracle=changed)
        for name in ('reviewed', 'domain', 'capsule'):
            value = dict(self.args[name], trusted=True, admitted=True, approved=True)
            with self.subTest(name=name), self.assertRaises(ValueError): self.prepare(**{name:value})

    def test_empty_skipped_optional_duplicate_and_nonzero_exit_cases_rejected(self):
        case = self.args['oracle']['tests'][0]
        variants = [[], [case,case], [dict(case,required=False)], [dict(case,skip_reason='not executed')],
                    [dict(case,expected_exit=2)], [dict(case,status='passed')], [dict(case,status='unknown')]]
        original = copy.deepcopy(self.args['oracle'])
        for cases in variants:
            self.repin('oracle', dict(original, tests=cases))
            with self.subTest(cases=cases), self.assertRaises(ValueError): self.prepare()
        self.repin('oracle', original)

    def test_explicit_linux_profile_fixed_paths_and_original_files_cannot_drift(self):
        for field, value in [('profile','macos-seatbelt'), ('container_subject_root',str(self.trusted/'subject')),
                             ('container_plan','/C/plan.json'), ('container_scratch_root','/T')]:
            old = copy.deepcopy(self.args['domain']); self.repin('domain', dict(old, **{field:value}))
            with self.subTest(field=field), self.assertRaises(ValueError): self.prepare()
            self.repin('domain', old)
        for name in ('collector.py','linux_contract.py','controller.py','recorder.py','review.json','domain.json','oracle.json','capsule.json',
                     'subject/delivery-binding.json','subject/artifact.txt','subject/check.py'):
            path = self.trusted / name; old = path.read_bytes(); path.chmod(0o600); path.write_bytes(b'changed')
            with self.subTest(path=name), self.assertRaises(ValueError): self.prepare()
            path.write_bytes(old)

    def test_darwin_plan_entry_collector_and_schema_branch_still_reject_linux(self):
        plan = self.prepare()
        with self.assertRaises(ValueError): darwin.validate(plan)
        raw=canonical(plan);(self.trusted/'plan.json').write_bytes(raw)
        with patch('subprocess.Popen',side_effect=AssertionError('Darwin must reject before launch')) as spawn:
            with self.assertRaises(ValueError): darwin.collect(self.trusted/'plan.json',darwin.digest(raw))
        spawn.assert_not_called()
        self.assertFalse((self.trusted/'intent.json').exists())
        self.assertFalse((self.trusted/'evidence.json').exists())
        oldpins = {k:self.args['reviewed'][k] for k in ('binding_sha256','capsule_sha256','oracle_sha256','collector_sha256')}
        with self.assertRaises(ValueError):
            prepare_quality_plan(**{k:self.args[k] for k in ('trusted_root','scratch_root','run_id','capsule','oracle','python_version')},reviewed=oldpins)
        schema = json.loads((ROOT / 'schemas/evidence.schema.json').read_bytes())
        self.assertEqual(darwin.digest(canonical(schema['$defs']['environment'])),
                         '7f11847684bce84ffc06c285b5403c90bb849506bc3758c781d317059494d631')
        self.assertEqual(darwin.digest(canonical(schema['$defs']['plan'])),
                         '7f7c468406a5719d46770afe85cb7f26000cbea257b2f48de45b9c1cb7cd8372')
        self.assertEqual(darwin.digest(canonical(schema['$defs']['evidence'])),
                         'f16381c5e9d4557f3f7cad7702e4d8c06154ba449ec856568ace8c244190cd5e')
