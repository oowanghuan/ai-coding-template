"""Prepared NOT_RUN: actual owned install/Git/Store; synthetic external inputs.

No native CLI, login, service, HTTP listener, quota probe or provider starts.
External observation/Owner references below are explicitly synthetic fixtures.
Tests never replace production observations with these records.
"""
import copy
from datetime import datetime,timedelta,timezone
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import test_native_install as fixture
from framework.core.protocol import load_json
from framework.lite import native_startup as subject
from framework.local.storage import canonical,fingerprint
from framework.local.store import Store

ROOT=Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires exact admitted owned fixture domain')
class NativeStartupTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.NativeInstallTests('test_prepare_real_git_and_original_plan_without_store_or_runtime_effect')
        self.addCleanup(self.f.doCleanups);self.f.setUp();self.installed=self.f.apply()
        self.store=Store(self.f.base/'project');state=self.state()
        sample=load_json(ROOT/'examples/protocol/in-progress.json')
        worker=copy.deepcopy(sample['workers'][0]);worker.update(principal='native-fixture-worker',
            role_refs=['role-owner'],capabilities=['code'],state='available',quota='available')
        provider=copy.deepcopy(next(p for p in sample['providers'] if p['id']==worker['provider_ref']));provider['adapter']='codex'
        host=copy.deepcopy(next(p for p in sample['hosts'] if p['id']==worker['host_ref']))
        session=copy.deepcopy(next(s for s in sample['sessions'] if s['worker_ref']==worker['id']))
        registration=dict(provider=provider,host=host,worker=worker,session=session)
        resource=dict(agent_tool='codex',model_provider='fixture-provider',model=None,credential_ref='opaque-fixture-ref')
        lifecycle=dict(workers=[dict(worker_id=worker['id'],quota_group='fixture-quota',auth_identity='fixture-login-observation',
            mode='dedicated',resource=resource,authenticated=True,authorized=True)],policy={})
        budget=dict(store_id=state['store_id'],project_id=state['snapshot']['project']['id'],
            budget='available',decision_ref='SYNTHETIC-original-owner-initial-budget-decision')
        self.requests=dict(format='native-startup-requests/1',setup_sha256=self.f.pin,
            installation_sha256=fingerprint(self.installed),store_id=state['store_id'],
            project_id=state['snapshot']['project']['id'],actor=self.f.setup['actor'],resource_observation_sha256=None,
            requests=[dict(action=action,operation_id='native-startup-fixture-'+str(i),
                expected_revision=state['revision']+i,payload=payload)
                for i,(action,payload) in enumerate(zip(subject.ACTIONS,(budget,registration,lifecycle)))])
        at=datetime.now(timezone.utc)
        self.observation=dict(format='native-startup-resource-observation/1',store_id=state['store_id'],
            registration_sha256=fingerprint(registration),lifecycle_sha256=fingerprint(lifecycle),
            observed_at=(at-timedelta(seconds=5)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            expires_at=(at+timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            evidence_refs=['SYNTHETIC fixture, not actual login/quota/admission'])
        self.arguments=self.args()

    def state(self):return self.store.inspect()['state']

    def args(self):
        raw=canonical(self.observation);pin=subject.installation._sha(raw)
        self.requests['resource_observation_sha256']=pin
        requests=canonical(self.requests)
        return dict(original_setup_bytes=self.f.raw,setup_sha256=self.f.pin,
            original_requests_bytes=requests,requests_sha256=subject.installation._sha(requests),
            resource_observation_bytes=raw,resource_observation_sha256=pin)

    def apply(self):return subject.apply_native_startup(**self.arguments)
    def read(self):return subject.read_native_startup(**self.arguments)

    def records(self):
        root=self.f.base/'resource-startup'
        return {p.name:p.read_bytes() for p in root.iterdir() if p.is_file()} if root.exists() else {}

    def test_real_installed_store_three_original_actions_without_grant_or_worker_start(self):
        before=self.state();result=self.apply();state=self.state()
        self.assertEqual(state['store_id'],before['store_id']);self.assertEqual(state['revision'],before['revision']+3)
        self.assertEqual(state['snapshot']['project']['budget'],'available')
        self.assertEqual([r['action'] for r in state['operations'].values()],list(subject.ACTIONS))
        for name in ('authorizations','assignments','checkpoints'):self.assertEqual(state['snapshot'][name],[])
        self.assertEqual(state['workspaces'],{});self.assertEqual(state['deliveries'],{})
        self.assertEqual(result['current_readiness'],'not_observed')
        self.assertFalse(result['execution_authorized']);self.assertFalse(result['worker_started'])
        self.assertFalse(result['engineering_accepted'])
        self.assertEqual(result['worker']['worker_id'],self.requests['requests'][1]['payload']['worker']['id'])
        # The actual existing product open path can consume this same Store.
        with subject.installation.open_native_app(**self.f.args) as app:
            self.assertEqual(app.handle('describe',{})['source'],'native_task')
        self.assertEqual(state,self.state())

    def test_replay_after_expiry_is_historical_and_does_not_refresh_runtime(self):
        first=self.apply();before=self.state();records=self.records()
        with patch.object(subject,'now',return_value='2099-01-01T00:00:00Z'), \
             patch.object(subject.Store,'change',side_effect=AssertionError('no historical effects')):
            self.assertEqual(self.apply(),first);self.assertEqual(self.read(),first)
        self.assertEqual(self.state(),before);self.assertEqual(self.records(),records)

    def test_wrong_pin_or_changed_original_store_is_rejected_before_effect(self):
        before=self.state()
        with self.assertRaises(ValueError):subject.apply_native_startup(**dict(self.arguments,requests_sha256='0'*64))
        self.requests['store_id']='another'
        with self.assertRaises(ValueError):subject.apply_native_startup(**self.args())
        self.assertEqual(self.state(),before);self.assertEqual(self.records(),{})

    def test_resource_bytes_pin_and_payload_binding_are_not_inferred(self):
        before=self.state()
        with self.assertRaises(ValueError):subject.apply_native_startup(**dict(self.arguments,resource_observation_bytes=b'{}'))
        self.observation['lifecycle_sha256']='0'*64
        with self.assertRaises(ValueError):subject.apply_native_startup(**self.args())
        self.assertEqual(self.state(),before);self.assertEqual(self.records(),{})

    def test_unverified_authentication_is_retained_and_never_promoted_available(self):
        member=self.requests['requests'][2]['payload']['workers'][0]
        member.update(authenticated=False,authorized=False)
        self.observation['lifecycle_sha256']=fingerprint(self.requests['requests'][2]['payload'])
        self.arguments=self.args();self.apply()
        current=self.state()['worker_runtime']['workers'][member['worker_id']]
        self.assertFalse(current['authenticated']);self.assertFalse(current['authorized'])
        self.assertEqual(current['status'],'authentication_required')

    def test_boolean_cas_or_missing_explicit_resource_observation_is_rejected(self):
        original=copy.deepcopy(self.requests)
        for mutation in ('bool-revision','missing-auth','integer-auth'):
            self.requests=copy.deepcopy(original)
            if mutation=='bool-revision':self.requests['requests'][0]['expected_revision']=False
            else:
                member=self.requests['requests'][2]['payload']['workers'][0]
                if mutation=='missing-auth':del member['authenticated']
                else:member['authenticated']=1
                self.observation['lifecycle_sha256']=fingerprint(self.requests['requests'][2]['payload'])
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):subject.apply_native_startup(**self.args())
        self.assertEqual(self.state()['operations'],{});self.assertEqual(self.records(),{})

    def test_expired_observation_or_stale_cas_starts_no_original_request(self):
        with patch.object(subject,'now',return_value=self.observation['expires_at']),self.assertRaises(ValueError):self.apply()
        for row in self.requests['requests']:row['expected_revision']+=1
        with self.assertRaises(ValueError):subject.apply_native_startup(**self.args())
        self.assertEqual(self.state()['operations'],{});self.assertEqual(self.records(),{})

    def test_before_commit_response_loss_preserves_unknown_and_never_resends(self):
        with patch.object(subject.Store,'change',side_effect=OSError('unknown original call')),self.assertRaises(OSError):self.apply()
        records=self.records();self.assertIn('00.intent.json',records);self.assertNotIn('00.result.json',records)
        with patch.object(subject.Store,'change',side_effect=AssertionError('no retry')):
            with self.assertRaises(ValueError):self.apply()
            with self.assertRaises(ValueError):self.read()
        self.assertEqual(self.records(),records);self.assertEqual(self.state()['operations'],{})

    def test_after_commit_response_loss_adopts_only_original_receipt(self):
        original=subject.Store.change
        def lost(store,*args,**kwargs):
            result=original(store,*args,**kwargs)
            raise OSError('lost committed reply')
        with patch.object(subject.Store,'change',new=lost),self.assertRaises(OSError):self.apply()
        state=self.state();first=copy.deepcopy(state['operations'])
        calls=[]
        def remaining(store,*args,**kwargs):
            calls.append(args[0]);return original(store,*args,**kwargs)
        with patch.object(subject.Store,'change',new=remaining):self.apply()
        self.assertEqual(calls,list(subject.ACTIONS[1:]))
        for key,value in first.items():self.assertEqual(self.state()['operations'][key],value)

    def test_persistence_failure_prevents_store_write_and_partial_folder_is_not_fresh(self):
        original=subject.installation._save
        def fail(path,raw):
            if path.name=='resource-observation.json':raise OSError('partial provenance')
            original(path,raw)
        with patch.object(subject.installation,'_save',side_effect=fail), \
             patch.object(subject.Store,'change',side_effect=AssertionError('must not execute')),self.assertRaises(OSError):self.apply()
        records=self.records();self.assertEqual(set(records),{'requests.json'})
        with self.assertRaises(OSError):self.apply()
        self.assertEqual(self.records(),records);self.assertEqual(self.state()['operations'],{})

    def test_changed_operation_or_unknown_tail_does_not_replace_original_inputs(self):
        self.apply();records=self.records();before=self.state()
        self.requests['requests'][0]['operation_id']='another'
        with self.assertRaises(ValueError):subject.apply_native_startup(**self.args())
        self.requests['requests'][0]['operation_id']='native-startup-fixture-0';self.arguments=self.args()
        (self.f.base/'resource-startup/unknown-tail').write_bytes(b'original unknown')
        with self.assertRaises(ValueError):self.read()
        self.assertEqual(self.state(),before)
        for key,value in records.items():self.assertEqual(self.records()[key],value)

    def test_no_completed_history_repair_and_links_or_fifo_are_rejected(self):
        self.apply();root=self.f.base/'resource-startup';path=root/'00.result.json';raw=path.read_bytes();path.unlink()
        with self.assertRaises(ValueError):self.apply()
        target=self.f.base/'owned-target';target.write_bytes(raw)
        path.symlink_to(target)
        with self.assertRaises((ValueError,OSError)):self.read()
        path.unlink();os.mkfifo(path)
        with self.assertRaises(ValueError):self.read()

    def test_historical_replay_does_not_reset_later_exhausted_project(self):
        result=self.apply();worker=result['worker']['worker_id'];state=self.state()
        self.store.change('worker-event',dict(worker_id=worker,event='budget_exhausted',budget_scope='project',
            source='project-budget-controller'),self.f.setup['actor'],state['revision'],'fixture-budget-exhaustion')
        before=self.state();self.assertEqual(before['snapshot']['project']['budget'],'exhausted')
        with patch.object(subject.Store,'change',side_effect=AssertionError('no budget reset')):
            self.assertEqual(self.apply(),result)
        self.assertEqual(self.state(),before)

    def test_read_only_missing_or_partial_completion_does_not_initialize_or_adopt(self):
        before=self.state()
        with self.assertRaises(ValueError):self.read()
        self.assertEqual(self.records(),{});self.assertEqual(self.state(),before)
        self.apply();path=self.f.base/'resource-startup/completed.json';path.unlink();records=self.records()
        with self.assertRaises(ValueError):self.read()
        self.assertEqual(self.records(),records)
