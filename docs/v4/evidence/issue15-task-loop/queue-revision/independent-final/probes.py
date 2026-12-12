"""Independent additional probes. Imported only inside the credentialless sandbox."""
import asyncio
import copy
import json
import unittest
import session_delivery as d
import continuation as c
import test_session_delivery as nf
import test_continuation as lf
import test_goal_continuation as gf


class ExtraNotificationTests(unittest.TestCase):
    setUp = nf.DeliveryTests.setUp
    record = nf.DeliveryTests.record

    def execute(self, client):
        try:
            return asyncio.run(d.deliver(self.base, self.binding, nf.COMMENT, nf.SHA, client))
        finally:
            print(json.dumps({'independent_probe': self._testMethodName,
                              'writes': client.writes(), 'rows': len(client.rows)}), flush=True)

    def test_same_cycle_queue_content_substitution_cannot_start(self):
        client = nf.FakeClient()
        client.after_add = lambda: client.rows[0].update(input=[{'type':'text','text':'different queued user instruction','text_elements':[]}])
        try: self.execute(client)
        except RuntimeError: pass
        self.assertEqual(client.writes(), ['thread/queue/add'])

    def test_same_cycle_queue_client_substitution_cannot_start(self):
        client = nf.FakeClient()
        client.after_add = lambda: client.rows[0].update(clientUserMessageId='unrelated-client')
        try: self.execute(client)
        except RuntimeError: pass
        self.assertEqual(client.writes(), ['thread/queue/add'])

    def test_read_failure_after_add_never_starts_and_recovers_same_id(self):
        client = nf.FakeClient()
        client.after_add = lambda: setattr(client, 'fail', 'account/rateLimits/read')
        self.assertEqual(self.execute(client)['state'], 'blocked')
        before = self.record()
        self.assertEqual(client.writes(), ['thread/queue/add'])
        client.fail = None; client.after_add = None
        self.assertEqual(self.execute(client)['state'], 'awaiting_model_ack')
        self.execute(client)
        self.assertEqual(client.writes(), ['thread/queue/add','thread/queue/start'])
        self.assertEqual(self.record()['client_id'], before['client_id'])

    def test_quota_read_changes_queued_content_cannot_start(self):
        client = nf.FakeClient(); reads = 0
        def mutate():
            nonlocal reads
            reads += 1
            if reads == 2:
                client.rows[0]['input'] = [{'type':'text','text':'edit during quota read','text_elements':[]}]
        client.after_quota = mutate
        try: self.execute(client)
        except RuntimeError: pass
        self.assertEqual(client.writes(), ['thread/queue/add'])

    def test_recovery_rejects_binding_cwd_drift(self):
        client = nf.FakeClient()
        client.after_add = lambda: setattr(client, 'quota', False)
        self.execute(client); before = self.path.read_bytes()
        client.quota = True
        (self.base/'session-binding.json').write_text(json.dumps(dict(self.binding,cwd='/unrelated/project')))
        self.assertEqual(self.execute(client)['state'], 'blocked')
        self.assertEqual(client.writes(), ['thread/queue/add'])
        self.assertEqual(self.path.read_bytes(), before)


class ExtraContinuationCases:
    api = lf.PulseTests.api
    run_pulse = lf.PulseTests.run_pulse
    ack = lf.PulseTests.ack
    advance = lf.PulseTests.advance

    def observe(self):
        print(json.dumps({'independent_probe': self._testMethodName, 'mode': self.mode,
                          'writes': self.client.writes(),'rows':len(self.client.rows)}),flush=True)

    def test_pause_during_quota_at_add_and_start(self):
        original = self.client.call
        reads = 0
        async def call(method, params):
            nonlocal reads
            value = await original(method, params)
            if method == 'account/rateLimits/read':
                reads += 1
                if reads == 2:
                    changed = copy.deepcopy(self.cfg); changed['owner_paused'] = True
                    c.atomic(self.base/'continuation-config.json',changed)
            return value
        self.client.call = call
        result = self.run_pulse(); self.observe()
        self.assertIn(result['state'], ['blocked','queued'])
        self.assertEqual(self.client.writes(), ['thread/queue/add'])

    def test_recovery_queue_content_drift_refuses_start(self):
        self.client.after_add = lambda: setattr(self.client,'status','active')
        self.assertEqual(self.run_pulse()['state'],'queued')
        self.client.status = 'idle'; self.client.rows[0]['input'] = [{'type':'text','text':'foreign content'}]
        with self.assertRaisesRegex(ValueError,'content mismatch'): self.run_pulse()
        self.observe(); self.assertEqual(self.client.writes(), ['thread/queue/add'])

    def test_binding_file_removed_at_quota_read_fails_closed(self):
        original = self.client.call
        async def call(method,params):
            value=await original(method,params)
            if method=='account/rateLimits/read': (self.base/'session-binding.json').unlink()
            return value
        self.client.call=call
        self.assertEqual(self.run_pulse()['state'],'blocked');self.observe()
        self.assertEqual(self.client.writes(),[])

    def queue_drift_at_quota(self, recover):
        if recover:
            self.client.after_add=lambda:setattr(self.client,'status','active')
            self.assertEqual(self.run_pulse()['state'],'queued')
            self.client.status='idle';self.client.after_add=None
        original=self.client.call;reads=0
        async def call(method,params):
            nonlocal reads
            value=await original(method,params)
            if method=='account/rateLimits/read':
                reads+=1
                if reads==(1 if recover else 2):
                    self.client.rows[0]['input']=[{'type':'text','text':'edit during quota read','text_elements':[]}]
            return value
        self.client.call=call
        try:self.run_pulse()
        except ValueError:pass
        self.observe();self.assertEqual(self.client.writes(),['thread/queue/add'])

    def test_same_cycle_quota_read_queue_edit_cannot_start(self):
        self.queue_drift_at_quota(False)

    def test_recovered_quota_read_queue_edit_cannot_start(self):
        self.queue_drift_at_quota(True)


class ExtraLegacyTests(ExtraContinuationCases, unittest.TestCase):
    mode='legacy';setUp=lf.PulseTests.setUp


class ExtraGoalTests(ExtraContinuationCases, unittest.TestCase):
    mode='goal';setUp=gf.GoalTests.setUp
