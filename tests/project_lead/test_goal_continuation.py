"""Goal-mode admission and two dependent deliveries; fake IPC under A01 only."""
import copy
from datetime import timedelta
import json
import unittest
from unittest.mock import patch

import continuation as c
import poll
import session_delivery
import test_continuation as legacy
from test_advice_notifications import row

AT=legacy.AT


class GoalTests(unittest.TestCase):
    api=legacy.PulseTests.api
    run_pulse=legacy.PulseTests.run_pulse
    ack=legacy.PulseTests.ack
    advance=legacy.PulseTests.advance

    def setUp(self):
        legacy.PulseTests.setUp(self)
        self.grant=dict(id='owner-goal-1',decision_ref='OD-10',scope_ref='OD-09+OD-10',
                        allowed_wps=['WP-004','WP-301','WP-302','WP-303'],
                        source_url='https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-123',
                        source_sha256='a'*64,termination='delivery_or_owner_stop',no_new_fees=True)
        self.ledger=[row(123,'Owner explicitly authorizes fixture goal; no new fees')]
        self.grant['source_sha256']=c.digest(self.ledger[0]['body'])
        self.cfg.update(goal_authorization=self.grant,expires_at='2000-01-01T00:00:00Z',max_activations=1,
                        owner_ledger_sha256=c.owner_ledger_fingerprint(self.ledger))
        c.atomic(self.base/'continuation-config.json',self.cfg)
        self.plan.update(version=2,scope_ref='OD-09+OD-10',authorization_ref=self.grant['id'],
                         expires_at=None,activation_budget=None)
        self.plan['items'][0].update(wp_id='WP-004',state='ready',owner_role='Project Lead',
                                   authorization_ref='OD-10',next_action='Produce the authorized document',
                                   acceptance=['Independent review of exact artifact'],updated_at=AT.isoformat())
        self.quota=True
        original=self.client.call
        async def with_quota(method,params):
            if method=='account/rateLimits/read':
                self.assertEqual(params,{'excludeResetCreditDetails':True,'supportsLunaReserve':False})
                return {'ordinaryUsageAllowed':self.quota,'rateLimits':{'primary':{'usedPercent':0,'resetsAt':0}}}
            return await original(method,params)
        self.client.call=with_quota

    def test_explicit_goal_grant_does_not_rewrite_or_reuse_expired_budget(self):
        before=(self.base/'continuation-config.json').read_bytes()
        for index in range(3):
            self.plan['items'][0]['progress']['checkpoint']='real-progress-'+str(index)
            result=self.run_pulse();self.assertEqual(result['state'],'awaiting_ack');self.ack(result);self.advance()
        self.assertEqual((self.base/'continuation-config.json').read_bytes(),before)
        self.assertEqual(result['lifetime_activations'],3)
        self.assertEqual(result['authorization_id'],self.grant['id'])

    def test_new_public_batch_alone_cannot_renew_expired_legacy_authorization(self):
        del self.cfg['goal_authorization'];c.atomic(self.base/'continuation-config.json',self.cfg)
        self.assertIn('expired',self.run_pulse()['reason']);self.assertEqual(self.client.writes(),[])

    def test_two_dependent_tasks_need_real_state_progress_not_ack(self):
        second=copy.deepcopy(self.plan['items'][0]);second.update(id='step-2',depends_on=['step-1']);self.plan['items'].append(second)
        result=self.run_pulse();self.assertEqual(result['selected_item'],'step-1');self.ack(result);self.advance()
        self.assertEqual(c.task_snapshot(self.plan,self.time)['ready'],['step-1'])
        self.plan['items'][0].update(status='done',state='accepted')
        self.plan['items'][0]['progress']['evidence_refs']=['accepted-exact-artifact']
        result=self.run_pulse();self.assertEqual(result['selected_item'],'step-2');self.ack(result);self.advance()
        self.plan['items'][1].update(status='done',state='accepted');writes=list(self.client.writes())
        self.assertEqual(self.run_pulse()['state'],'completed');self.assertEqual(self.client.writes(),writes)

    def test_goal_does_not_remove_no_progress_guard(self):
        for _ in range(2):self.ack(self.run_pulse());self.advance()
        self.plan['batch_id']='new-batch-not-new-progress'
        self.assertEqual(self.run_pulse()['state'],'stalled');self.assertEqual(len(self.client.writes()),4)

    def test_refreshing_read_cache_cannot_replace_edited_or_deleted_grant_source(self):
        self.ledger[0]['body']='Changed grant boundary'
        self.cfg['owner_ledger_sha256']=c.owner_ledger_fingerprint(self.ledger);c.atomic(self.base/'continuation-config.json',self.cfg)
        self.assertEqual(self.run_pulse()['state'],'blocked')
        self.ledger=[];self.cfg['owner_ledger_sha256']=c.owner_ledger_fingerprint(self.ledger);c.atomic(self.base/'continuation-config.json',self.cfg)
        self.assertEqual(self.run_pulse()['state'],'blocked');self.assertEqual(self.client.writes(),[])

    def test_goal_requires_registered_scope_and_does_not_expand_fees(self):
        for key,value in [('allowed_wps',['WP-403']),('no_new_fees',False),('decision_ref','technical-GO')]:
            cfg=copy.deepcopy(self.cfg);cfg['goal_authorization'][key]=value;c.atomic(self.base/'continuation-config.json',cfg)
            with self.assertRaises(ValueError):self.run_pulse()
        self.assertEqual(self.client.writes(),[])

    def test_unknown_old_binding_survives_new_goal(self):
        result=self.run_pulse();directory=self.base/'continuations';path=directory/(result['event'].split(':')[1]+'.json')
        record=c.read(path);record['thread_id']='11111111-1111-1111-1111-111111111111';c.atomic(path,record);before=path.read_bytes()
        self.advance();self.assertIn('another binding',self.run_pulse()['reason']);self.assertEqual(path.read_bytes(),before)
        self.assertEqual(len(self.client.writes()),2)

    def test_task_expiry_and_all_blocked_have_release_reason_without_activation(self):
        item=self.plan['items'][0];item['authorization_expires_at']=(AT-timedelta(seconds=1)).isoformat()
        result=self.run_pulse();self.assertEqual(result['state'],'blocked');self.assertIn('expired',result['tasks']['blocked'][0]['reason'])
        item.pop('authorization_expires_at');item.update(status='blocked',state='in_review',blocked_reason='Advisor: exact version review pending')
        result=self.run_pulse();self.assertIn('Advisor',result['tasks']['blocked'][0]['reason']);self.assertEqual(self.client.writes(),[])

    def test_disabled_activation_still_reports_task_snapshot(self):
        self.cfg['enabled']=False;c.atomic(self.base/'continuation-config.json',self.cfg)
        result=c.inspect_work(self.base,self.api,self.time)
        self.assertEqual(result['state'],'observed');self.assertEqual(result['tasks']['ready'],['step-1'])
        self.assertIn('automatic activation disabled',result['activation_blockers']);self.assertEqual(self.client.writes(),[])

    def test_quota_false_or_unknown_never_activates_or_infers_recovery_from_reset(self):
        for value in (False,None):
            self.quota=value;result=self.run_pulse();self.assertEqual(result['state'],'blocked')
            self.assertEqual(self.client.writes(),[])
            self.assertEqual(list((self.base/'continuations').glob('*.ack.json')),[])
        self.quota=True;self.assertEqual(self.run_pulse()['state'],'awaiting_ack')

    def test_quota_recovery_does_not_override_owner_pause(self):
        self.quota=False;self.assertEqual(self.run_pulse()['state'],'blocked')
        self.cfg['owner_paused']=True;c.atomic(self.base/'continuation-config.json',self.cfg);self.quota=True
        self.assertIn('Owner pause',self.run_pulse()['reason']);self.assertEqual(self.client.writes(),[])

    def test_quota_loss_after_queue_add_preserves_row_then_starts_same_row_once(self):
        self.client.after_add=lambda:setattr(self,'quota',False)
        result=self.run_pulse();self.assertEqual(result['delivery_state'],'queued');self.assertEqual(self.client.writes(),['thread/queue/add'])
        self.quota=True;self.client.after_add=None;result=self.run_pulse();self.assertEqual(result['state'],'awaiting_ack')
        self.assertEqual(self.client.writes(),['thread/queue/add','thread/queue/start'])

    def test_dependency_cycle_and_false_done_rejected(self):
        second=copy.deepcopy(self.plan['items'][0]);second.update(id='step-2',depends_on=['step-1']);self.plan['items'].append(second)
        self.plan['items'][0]['depends_on']=['step-2']
        with self.assertRaisesRegex(ValueError,'cycle'):self.run_pulse()
        self.plan['items'][0].update(depends_on=[],status='done',state='in_review')
        with self.assertRaisesRegex(ValueError,'accepted'):self.run_pulse()


class EventContractTests(unittest.TestCase):
    def test_usage_rpc_does_not_allow_reserve_reset_or_arbitrary_account_actions(self):
        for method,params in [('account/rateLimits/read',{'supportsLunaReserve':True}),
                              ('account/rateLimits/read',{}),
                              ('account/rateLimits/consumeResetCredit',{})]:
            with self.assertRaises(RuntimeError):session_delivery.validate_native_call(method,params,{'thread_id':'bound-only'})

    def test_handoff_is_detected_and_exact_receipt_prevents_replay(self):
        event=row(7383397455,'[Advisor · 交接协调] switch machine')
        self.assertEqual(poll.pending([event]),[(event,'unbound')])
        receipt=row(7385680250,'[Project Lead · 换机接管回执]\n<!-- v4-pl:7383397455:unbound -->\nhandled')
        self.assertEqual(poll.pending([event,receipt]),[])

    def test_unsolicited_review_is_audited_without_inventing_a_request(self):
        event=row(7384340899,'[Advisor · 评审] proactive issue15 finding')
        self.assertEqual(poll.pending([event]),[])
        self.assertEqual(poll.review_audit([event])['unhandled'],[dict(comment_id=7384340899,subject_sha='unbound',reason='no_matching_review_request')])

    def test_unknown_trusted_role_is_visible_not_executable_and_can_be_reconciled(self):
        event=row(100,'[Advisor · 未登记类型] do something')
        self.assertEqual(poll.pending([event]),[]);self.assertEqual(poll.review_audit([event])['unclassified_role_mentions'],[100])
        receipt=row(101,'[Project Lead · 意见处理]\n<!-- v4-pl:100:unbound -->\nrejected; no execution')
        self.assertEqual(poll.review_audit([event,receipt])['unclassified_role_mentions'],[])
