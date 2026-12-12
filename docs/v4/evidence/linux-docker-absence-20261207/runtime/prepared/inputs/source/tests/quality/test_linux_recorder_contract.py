"""Prepared v2 contract tests, NOT_RUN; all Docker/prepare records are synthetic.

Only a later reviewed isolated harness may import this module. Prepared calls exercise actual recorder APIs against a synthetic daemon;
no actual Docker, checker or container execution is represented. Owned Git capsules and aggregation/Gate API
calls are test mechanics, never external approval or actual OS observations.
Original v1 tests remain unmodified and are not inherited/discovered here.
"""
import copy
import json
import os
from pathlib import Path
import unittest

from framework.lite.linux_quality_handoff import prepare_linux_quality_plan, prepare_linux_recorder_plan
from framework.quality import collector as base
from framework.quality import linux_contract as contract

from test_linux_quality_receipt import (
    LinuxQualityReceiptTests as V1, EXPECTED, WRONG, RUN, CASE, canonical)


def upgrade_fixture(args, recorder, daemon):
    """Reuse actual producer and shared fake daemon, never handwrite CLI steps."""
    from test_linux_document_recorder import prepare_fixture
    prepare_fixture(args, recorder, daemon)
    return args


@unittest.skipUnless(os.environ.get('V4_TEST_LINUX_RECORDER_CONTRACT')=='1',
                     'SOURCE only; exact future isolated validation required')
class LinuxRecorderContractTests(unittest.TestCase):
    def setUp(self):
        V1.setUp(self);self._open_producer_fixture()

    def _open_producer_fixture(self, python_bytes=None):
        # Candidate/helper imports happen only in the future isolated suite.
        from test_linux_document_recorder import fake_recorder
        owner=Path(self.args['trusted_root']).parent
        Path(self.args['trusted_root']).rename(owner/'T')
        Path(self.args['scratch_root']).rename(owner/'C')
        self.args.update(trusted_root=str(owner/'T'),scratch_root=str(owner/'C'))
        self.trusted=owner/'T'
        context=fake_recorder(owner);self.recorder,self.daemon=context.__enter__()
        self.addCleanup(context.__exit__,None,None,None)
        if python_bytes is not None:self.daemon.python_bytes=python_bytes
        upgrade_fixture(self.args,self.recorder,self.daemon)

    register_plan=V1.register_plan
    gate=V1.gate
    collect=V1.collect
    assert_collection_refused=V1.assert_collection_refused

    def prepare(self,**updates):
        return prepare_linux_recorder_plan(**dict(self.args,**updates))

    def new_fixture(self,name):
        V1.new_fixture(self,name);self._open_producer_fixture()

    def repin_prepare(self,name,mutate):
        """Explicit synthetic operator re-review for semantic negative tests."""
        directory=self.trusted/'preparation';path=directory/name
        obj=json.loads(path.read_bytes());mutate(obj);raw=canonical(obj);path.write_bytes(raw)
        manifest=json.loads((directory/'manifest.json').read_bytes());manifest['records'][name]=base.digest(raw)
        raw=canonical(manifest);(directory/'manifest.json').write_bytes(raw)
        self.args['domain']['prepare_manifest_sha256']=base.digest(raw)
        raw=canonical(self.args['domain']);(self.trusted/'domain.json').write_bytes(raw)
        self.args['reviewed']['domain_sha256']=base.digest(raw)

    def rewrite_case(self,name,mutate):
        directory=self.trusted/'records'/CASE;path=directory/name
        value=json.loads(path.read_bytes());mutate(value[0] if name in ('created.json','stopped.json') else value);raw=canonical(value);path.write_bytes(raw)
        if name!='terminal.json':
            terminal=json.loads((directory/'terminal.json').read_bytes());terminal[name[:-5]+'_sha256']=base.digest(raw)
            if name in ('intent.json','stopped.json'):
                cleanup=json.loads((directory/'cleanup.json').read_bytes());cleanup[name[:-5]+'_sha256']=base.digest(raw)
                cr=canonical(cleanup);(directory/'cleanup.json').write_bytes(cr);terminal['cleanup_sha256']=base.digest(cr)
            (directory/'terminal.json').write_bytes(canonical(terminal))

    def records(self, stdout=EXPECTED, stderr=b'', exit_code=0):
        """Actual record producer on the fake daemon; no Docker/checker execution."""
        self.daemon.stdout=stdout;self.daemon.stderr=stderr;self.daemon.exit_code=exit_code
        (self.trusted/'trust.json').write_bytes(self.trust_path.read_bytes())
        registration=dict(format='linux-document-recorder-registration/1',run_id=RUN,case_id=CASE,
            prepare_manifest_sha256=self.args['domain']['prepare_manifest_sha256'],plan_sha256=self.plan_pin,
            **{k:self.args['reviewed'][k] for k in ('domain_sha256','oracle_sha256','review_sha256','controller_sha256','recorder_sha256')},
            trust_sha256=self.trust_pin,created_at=self.daemon.utc(),
            expires_at=json.loads((self.trusted/'preparation.json').read_bytes())['expires_at'])
        raw=canonical(registration);(self.trusted/'final-registration.json').write_bytes(raw)
        return self.recorder.record(base.digest(raw))

    def test_explicit_v2_plan_single_case_and_v1_default_refuses_upgrade(self):
        with self.assertRaises(ValueError):prepare_linux_quality_plan(**self.args)
        plan=self.prepare()
        self.assertEqual(plan['format'],'linux-document-quality-plan/2')
        self.assertEqual(plan['environment']['sandbox'],'linux-fixed-document-container/2')
        self.assertEqual(len(plan['tests']),1);self.assertEqual(plan['tests'][0]['input'],'')
        self.assertNotIn('plan_sha256',self.args['domain']['image_payload'])
        self.assertNotIn('review_sha256',self.args['domain']['image_payload'])

    def test_created_then_real_shaped_stopped_passes_without_running_observation(self):
        self.register_plan();self.records();self.collect();result=self.gate()
        self.assertEqual(result['status'],'passed',result)
        evidence=json.loads((self.trusted/'evidence.json').read_bytes())
        self.assertEqual(evidence['format'],'linux-document-quality-evidence/2')
        case=evidence['cases'][0];self.assertIn('created_sha256',case);self.assertNotIn('boundary_sha256',case)
        self.assertFalse((self.trusted/'records'/CASE/'boundary.json').exists())
        created=json.loads((self.trusted/'records'/CASE/'created.json').read_bytes())[0]
        self.assertEqual(created['State']['Status'],'created');self.assertEqual(created['State']['Pid'],0)
        self.assertFalse(created['State']['Running'])
        self.assertEqual(evidence['linux_document']['prepare_manifest_sha256'],self.args['domain']['prepare_manifest_sha256'])

    def test_complete_wrong_output_still_fails_independent_oracle(self):
        self.register_plan();self.records(stdout=WRONG);self.collect();result=self.gate()
        self.assertEqual(result['status'],'failed',result)

    def test_v2_refuses_extra_case_or_nonempty_stdin(self):
        original=copy.deepcopy(self.args['oracle'])
        for tests in ([original['tests'][0],dict(original['tests'][0],id='second')],
                      [dict(original['tests'][0],input='arbitrary input')]):
            value=dict(original,tests=tests);self.args['oracle']=value;raw=canonical(value)
            (self.trusted/'oracle.json').write_bytes(raw);self.args['reviewed']['oracle_sha256']=base.digest(raw)
            with self.assertRaises(ValueError):self.prepare()

    def test_original_preparation_unknown_or_other_image_refused_after_repin(self):
        mutations=[lambda row:row.update(state='unknown'),lambda row:row.update(pending_effect='commit'),
            lambda row:row.update(image_sha256='0'*64),lambda row:row.update(operation_id='other:image'),
            lambda row:row.update(case_id='other-case'),lambda row:row.update(registration_sha256='0'*64)]
        for index,change in enumerate(mutations):
            self.new_fixture('prepare-negative-'+str(index));self.repin_prepare('operation.json',change)
            with self.subTest(index=index),self.assertRaises(ValueError):self.prepare()

    def test_derived_image_wrong_layer_or_configuration_refused(self):
        mutations=[lambda rows:rows[0].update(Id='sha256:'+'0'*64),
            lambda rows:rows[0]['RootFS']['Layers'].reverse(),
            lambda rows:rows[0]['Config'].update(Entrypoint=['/bin/sh']),
            lambda rows:rows[0]['Config']['Labels'].update({'v4.plan':'unreviewed-plan'})]
        for index,change in enumerate(mutations):
            self.new_fixture('image-negative-'+str(index));self.repin_prepare('derived-image.json',change)
            with self.subTest(index=index),self.assertRaises(ValueError):self.prepare()

    def test_image_payload_role_hash_and_subject_binding_cannot_be_replaced(self):
        variants=[lambda p:p['placeholder'].update(role='real-quality-plan'),
            lambda p:p['placeholder'].update(sha256='0'*64),lambda p:p['placeholder'].update(path='/C/plan.json'),
            lambda p:p.update(subject_manifest_sha256='0'*64),lambda p:p.update(plan_sha256='0'*64)]
        for index,change in enumerate(variants):
            self.new_fixture('payload-negative-'+str(index));change(self.args['domain']['image_payload'])
            raw=canonical(self.args['domain']);(self.trusted/'domain.json').write_bytes(raw)
            self.args['reviewed']['domain_sha256']=base.digest(raw)
            with self.subTest(index=index),self.assertRaises(ValueError):self.prepare()

    def test_created_running_nonzero_pid_and_started_timestamp_are_not_preserved_created(self):
        changes=[lambda row:row['State'].update(Running=True,Status='running',Pid=123),
            lambda row:row['State'].update(Pid=123),lambda row:row['State'].update(StartedAt='2026-12-07T00:00:02Z'),
            lambda row:row.update(Created='2026-12-07T00:00:04Z')]
        for index,change in enumerate(changes):
            self.new_fixture('created-negative-'+str(index));self.register_plan();self.records()
            self.rewrite_case('created.json',change);self.assert_collection_refused()

    def test_created_and_stopped_must_keep_same_original_cid_creation_and_config(self):
        changes=[lambda row:row.update(Id='0'*64),lambda row:row.update(Created='2026-12-07T00:00:00Z'),
            lambda row:row['Config'].update(OpenStdin=False),lambda row:row['State'].update(Running=True),
            lambda row:row['State'].update(StartedAt='0001-01-01T00:00:00Z')]
        for index,change in enumerate(changes):
            self.new_fixture('stopped-negative-'+str(index));self.register_plan();self.records()
            self.rewrite_case('stopped.json',change);self.assert_collection_refused()

    def test_v1_and_v2_raw_record_formats_cannot_be_mixed(self):
        for index,(name,kind) in enumerate([('intent.json','case-intent'),('terminal.json','case-terminal'),('cleanup.json','case-cleanup')]):
            self.new_fixture('mixed-'+str(index));self.register_plan();self.records()
            self.rewrite_case(name,lambda row:row.update(format='linux-quality-'+kind+'/1'))
            self.assert_collection_refused()

    def test_gate_rereads_preparation_raw_bytes_and_manifest(self):
        self.register_plan();self.records();self.collect();self.assertEqual(self.gate()['status'],'passed')
        (self.trusted/'preparation/00.stdout').write_bytes(b'changed original prepare log')
        result=self.gate();self.assertEqual(result['status'],'unverifiable',result)

    def test_unknown_case_preserves_original_aggregation_and_refuses_replay(self):
        self.register_plan();self.records();self.rewrite_case('terminal.json',lambda row:row.update(state='unknown'))
        self.assert_collection_refused();intent=(self.trusted/'aggregation-intent.json').read_bytes()
        self.assert_collection_refused();self.assertEqual((self.trusted/'aggregation-intent.json').read_bytes(),intent)

    def test_original_prepare_steps_unknown_missing_eof_and_duplicate_are_refused(self):
        changes=[lambda op:op['steps'][0].update(state='unknown'),
            lambda op:op['steps'][3].update(stdout_eof=False),
            lambda op:op['steps'][4].update(input_sha256='0'*64),
            lambda op:op['steps'][2].update(index=1),
            lambda op:op['steps'][3].update(stdout_size=0),
            lambda op:op['steps'].pop()]
        for index,change in enumerate(changes):
            self.new_fixture('step-negative-'+str(index));self.repin_prepare('operation.json',change)
            with self.subTest(index=index),self.assertRaises(ValueError):self.prepare()

    def test_python_archive_over_four_mib_is_bounded_and_original_member_is_verified(self):
        V1.new_fixture(self,'large-python')
        self._open_producer_fixture(python_bytes=b's'*(4*1024*1024+1))
        plan=self.prepare();self.assertEqual(plan['format'],contract.PLAN_V2)
        self.assertGreater((self.trusted/'preparation/03.stdout').stat().st_size,4*1024*1024)
        from test_linux_document_recorder import FakeDaemon
        raw=FakeDaemon.archive('python3.12',b'abc')
        with self.assertRaises(ValueError):contract.archive_member(raw,'python3.12',2)
        with self.assertRaises(ValueError):contract.archive_member(b'not a tar archive','python3.12',24*1024*1024)
        with self.assertRaises(ValueError):contract.archive_member(raw,'wrong-member',24*1024*1024)

    def test_record_operation_unknown_and_raw_capture_disagreement_refuse_aggregation(self):
        for index,change in enumerate([lambda op:op.update(state='unknown'),
                lambda op:op['steps'][2].update(stdout_eof=False),
                lambda op:op['steps'][4].update(argv=['rm','another-cid'])]):
            self.new_fixture('record-operation-negative-'+str(index));self.register_plan();self.records()
            path=self.trusted/'record-operation.json';value=json.loads(path.read_bytes());change(value)
            raw=canonical(value);path.write_bytes(raw)
            self.rewrite_case('terminal.json',lambda row:row.update(operation_sha256=base.digest(raw)))
            self.assert_collection_refused()

    def test_external_final_registration_must_keep_original_window_and_trust(self):
        for index,change in enumerate([lambda row:row.update(trust_sha256='0'*64),
                lambda row:row.update(expires_at='2026-12-07T00:30:00Z'),
                lambda row:row.update(prepare_manifest_sha256='0'*64)]):
            self.new_fixture('registration-negative-'+str(index));self.register_plan();self.records();self.collect()
            path=self.trusted/'record-registration.json';value=json.loads(path.read_bytes());change(value)
            path.write_bytes(canonical(value))
            self.assertEqual(self.gate()['status'],'unverifiable')
