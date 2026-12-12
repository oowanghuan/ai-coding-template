"""Explicit trusted-controller document grants, tested only under outer A01."""
import copy
from datetime import datetime, timedelta, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_lite_intake as fixture
from framework.core.protocol import load_json, validate
from framework.local.storage import atomic_json, fingerprint
from framework.local.store import Store, now

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires A01')
class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        fixture.LiteIntakeTests.setUp(self)
        self.store = Store(self.root)
        # Explicit synthetic project setup, not an API granting project budget.
        state = self.store.inspect()['state']
        state['snapshot']['project']['budget'] = 'available'
        state['snapshot']['hosts'] = [copy.deepcopy(load_json(ROOT / 'examples/protocol/in-progress.json')['hosts'][0])]
        self.host = state['snapshot']['hosts'][0]['id']
        atomic_json(self.state_path, state)
        self.draft = fixture.intake.plan_document_task(self.root, fixture.REQUEST)
        self.store.change('register-document-task', self.draft, 'fixture-owner', state['revision'], 'registered')
        self.reset_before()

    def state(self):
        return self.store.inspect()['state']

    def reset_before(self):
        self.before = self.state_path.read_bytes()

    def request(self):
        wp = self.state()['snapshot']['work_packages'][-1]
        return dict(registration_operation_id='registered', draft=copy.deepcopy(self.draft),
                    work_package_sha256=fingerprint(wp), work_package_revision=wp['revision'],
                    decision_ref='fixture-owner-decision:one-document',
                    expires_at=(datetime.now(timezone.utc) + timedelta(minutes=15)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                    environment_refs=[self.host], confirmed_risk='medium')

    def authorize(self, request=None, actor='fixture-owner', operation='authorize', revision=None, **kw):
        return self.store.change('authorize-document-task', self.request() if request is None else request,
            actor, self.state()['revision'] if revision is None else revision, operation, **kw)

    def unchanged(self):
        self.assertEqual(self.before, self.state_path.read_bytes())

    def test_exact_grant_preserves_other_authority_and_does_not_claim(self):
        before = self.state(); request = self.request()
        result = self.authorize(request)['operation']['result']; after = self.state()
        wp = after['snapshot']['work_packages'][-1]; grant = after['snapshot']['authorizations'][-1]
        self.assertEqual(wp['authorization_ref'], grant['id'])
        self.assertEqual(grant['wp_refs'], [wp['id']])
        self.assertEqual(grant['role_refs'], [wp['accountable_role']])
        self.assertEqual(grant['allowed_paths'], wp['allowed_paths'])
        self.assertEqual(grant['environment_refs'], [self.host])
        self.assertEqual(grant['external_effects'], [])
        self.assertEqual(grant['expires_at'], request['expires_at'])
        self.assertEqual(wp['state'], 'planned'); self.assertEqual(wp['risk'], 'medium')
        self.assertEqual(wp['blocking_conditions'], []); self.assertEqual(wp['revision'], 1)
        for field in ['assignment_ref','implementer','reviewer','acceptor','checkpoint_ref']:
            self.assertIsNone(wp[field])
        self.assertFalse(result['worker_started'])
        self.assertEqual(before['snapshot']['work_packages'][:-1], after['snapshot']['work_packages'][:-1])
        for field in ['hosts','workers','sessions','assignments','checkpoints']:
            self.assertEqual(before['snapshot'][field], after['snapshot'][field])
        for field in ['workspaces','tokens','deliveries']:
            self.assertEqual(before[field], after[field])
        self.assertEqual(after['snapshot']['project']['budget'], 'available')
        self.assertEqual(validate(after['snapshot'], now()), [])

    def test_exact_operation_replays_before_stale_revision_even_after_file_removed(self):
        request = self.request(); first = self.authorize(request)
        before = self.state_path.read_bytes(); (self.root/'docs/welcome.md').unlink()
        again = self.authorize(request, revision=0)
        self.assertTrue(again['replayed']); self.assertEqual(first['operation'], again['operation'])
        self.assertEqual(before, self.state_path.read_bytes())

    def test_lost_receipt_does_not_create_second_grant(self):
        request = self.request()
        def fail(phase):
            if phase == 'after_commit': raise RuntimeError('lost receipt')
        with self.assertRaisesRegex(RuntimeError, 'lost receipt'): self.authorize(request, fault=fail)
        self.assertTrue(self.authorize(request, revision=0)['replayed'])
        self.assertEqual(len(self.state()['snapshot']['authorizations']), 1)

    def test_foreign_actor_and_stale_or_boolean_revision_rejected(self):
        for options in [dict(actor='worker'),dict(revision=0),dict(revision=True)]:
            with self.subTest(options=options), self.assertRaises(ValueError): self.authorize(**options)
            self.unchanged()

    def test_strict_payload_rejects_broader_rights_and_unconfirmed_risk(self):
        for key,value in [('allowed_paths',['docs/']),('budget','available'),('external_effects',['publish']),
                          ('role_refs',['role-owner']),('confirmed_risk','low'),('confirmed_risk','high'),
                          ('decision_ref',''),('environment_refs',[]),('environment_refs',['unknown-host']),
                          ('environment_refs',[self.host,self.host]),('work_package_revision',False),
                          ('work_package_sha256','0'*64),('registration_operation_id','missing')]:
            with self.subTest(key=key,value=value), self.assertRaises(ValueError): self.authorize(dict(self.request(),**{key:value}))
            self.unchanged()

    def test_expired_or_overlong_grants_rejected(self):
        for expiry in ['2000-01-01T00:00:00Z','2099-01-01T00:00:00Z','invalid']:
            with self.subTest(expiry=expiry), self.assertRaises(ValueError): self.authorize(dict(self.request(),expires_at=expiry))
            self.unchanged()

    def test_paused_unknown_and_exhausted_budget_are_not_changed(self):
        original=self.state()
        for field,value in [('paused',True),('budget','unknown'),('budget','exhausted')]:
            state=copy.deepcopy(original);state['snapshot']['project'][field]=value;atomic_json(self.state_path,state);self.reset_before()
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):self.authorize()
            self.unchanged()

    def test_full_initial_wp_binding_rejects_changed_blockers_or_risk(self):
        original=self.state()
        for key,value in [('blocking_conditions',['unknown effect']),('risk','high'),('allowed_paths',['docs/']),
                          ('reviewer','fixture-owner'),('positive_criteria',['weakened'])]:
            state=copy.deepcopy(original);state['snapshot']['work_packages'][-1][key]=value;atomic_json(self.state_path,state);self.reset_before()
            with self.subTest(key=key),self.assertRaises(ValueError):self.authorize()
            self.unchanged()

    def test_registration_receipt_intent_and_result_are_checked(self):
        original=self.state()
        for key,value in [('intent','0'*64),('actor','different-owner'),('action','claim'),('status','proposed')]:
            state=copy.deepcopy(original);state['operations']['registered'][key]=value
            # Some forged status values fail Store shape before the action; both are safe rejection.
            atomic_json(self.state_path,state);self.reset_before()
            with self.subTest(key=key),self.assertRaises(ValueError):self.authorize()
            self.unchanged()

    def test_changed_draft_cannot_reuse_original_registration(self):
        request=self.request();request['draft']['work_package']['positive_criteria']=['changed']
        with self.assertRaises(ValueError):self.authorize(request)
        self.unchanged()

    def test_dirty_scope_and_changed_guide_rejected(self):
        target=self.root/'docs/welcome.md';raw=target.read_bytes();target.write_text('dirty')
        with self.assertRaises(ValueError):self.authorize()
        self.unchanged();target.write_bytes(raw)
        guide=self.root/self.draft['context']['guide']['path'];guide.write_text('changed guide')
        with self.assertRaises(ValueError):self.authorize()
        self.unchanged()

    def test_new_operation_cannot_grant_again_and_changed_actor_cannot_replay(self):
        request=self.request();self.authorize(request);self.reset_before()
        for options in [dict(operation='again'),dict(actor='worker')]:
            with self.subTest(options=options),self.assertRaises(ValueError):self.authorize(request,**options)
            self.unchanged()

    def test_real_cli_authorization_and_usage(self):
        request=self.request();payload=self.root.parent/'authorization.json';payload.write_text(json.dumps(request))
        result=subprocess.run([sys.executable,'-B','-S',str(ROOT/'scripts/v4_local.py'),'authorize-document-task',
            '--root',str(self.root),'--actor','fixture-owner','--input',str(payload),'--expected-revision',str(self.state()['revision']),
            '--operation-id','cli-authorization'],capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse(json.loads(result.stdout)['operation']['result']['worker_started'])

    def test_authorized_task_can_use_original_claim_only_with_registered_worker(self):
        self.authorize();state=self.state();sample=load_json(ROOT/'examples/protocol/in-progress.json')
        worker=copy.deepcopy(sample['workers'][0]);worker.update(principal='fixture-worker',role_refs=['role-owner'],capabilities=['spec'],state='available')
        provider=next(x for x in sample['providers'] if x['id']==worker['provider_ref'])
        session=next(x for x in sample['sessions'] if x['worker_ref']==worker['id'])
        self.store.change('register-worker',dict(worker=worker,provider=provider,host=state['snapshot']['hosts'][0],session=session),
            'fixture-owner',state['revision'],'worker-register')
        result=self.store.change('claim',dict(wp_id=self.draft['work_package']['id'],worker_id=worker['id'],session_id=session['id'],lease_seconds=30),
            'fixture-worker',self.state()['revision'],'claim-authorized')
        self.assertIsNotNone(result['operation']['result']['assignment_id'])
        self.assertEqual(self.state()['snapshot']['work_packages'][-1]['state'],'ready')

    def test_lock_free_validation_and_final_cas_refuses_same_revision_change(self):
        from framework.local import task_authorization
        original=task_authorization.check_sources
        def mutate(*args,**kwargs):
            with (self.root/'.ai-org/lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                state=self.state_no_lock();state['snapshot']['project']['paused']=True;atomic_json(self.state_path,state)
            return original(*args,**kwargs)
        with patch.object(task_authorization,'check_sources',mutate),self.assertRaisesRegex(ValueError,'revision conflict'):
            self.authorize()
        self.assertTrue(self.state()['snapshot']['project']['paused'])
        self.assertEqual(self.state()['snapshot']['authorizations'],[])

    def state_no_lock(self):
        return json.loads(self.state_path.read_text())

    def test_expiration_while_file_checks_run_is_rejected_at_commit(self):
        from framework.local import task_authorization
        current=now()
        expiry=(datetime.strptime(current,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)+timedelta(seconds=30)).strftime('%Y-%m-%dT%H:%M:%SZ')
        request=dict(self.request(),expires_at=expiry);revision=self.state()['revision']
        with patch('framework.local.store.now',side_effect=[current,expiry]),self.assertRaisesRegex(ValueError,'expired'):
            self.authorize(request,revision=revision)
        self.unchanged()

    def test_changed_installation_between_source_observations_is_refused(self):
        from framework.local import task_authorization
        original=task_authorization.check_sources;calls=[0]
        def change(*args,**kwargs):
            result=original(*args,**kwargs);calls[0]+=1
            if calls[0]==1:
                path=self.root/'.ai-org/install-journal.json';journal=json.loads(path.read_text())
                journal['transaction_id']='different-completed-installation';atomic_json(path,journal)
            return result
        with patch.object(task_authorization,'check_sources',change),self.assertRaisesRegex(ValueError,'installation changed'):
            self.authorize()
        self.unchanged()

