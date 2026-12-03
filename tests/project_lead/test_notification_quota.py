"""No real account calls: exercise every notification write boundary and recovery."""
import json
import unittest
import test_session_delivery as legacy


class NotificationQuotaTests(unittest.TestCase):
    setUp = legacy.DeliveryTests.setUp
    def deliver(self, client, comment=legacy.COMMENT):
        try: return legacy.DeliveryTests.deliver(self, client, comment)
        finally:
            names = client.writes()
            print(json.dumps({'notification_admission_probe': {
                'scenario': self._testMethodName,
                'thread_status': client.metadata['status']['type'],
                'quota_after_call': client.quota,
                'writes': {name: names.count(name) for name in
                           ('thread/queue/add', 'thread/queue/start', 'turn/steer')},
                'queued_rows': len(client.rows)}}), flush=True)
    record = legacy.DeliveryTests.record
    history = legacy.DeliveryTests.history
    lost_start = legacy.DeliveryTests.lost_start

    def test_unavailable_permission_retains_event_without_any_write(self):
        for state in ('idle', 'active'):
            for allowed in (False, None, 'true'):
                with self.subTest(state=state, allowed=allowed):
                    c = legacy.FakeClient(state); c.quota = allowed
                    result = self.deliver(c)
                    self.assertEqual(result['state'], 'blocked')
                    self.assertEqual(c.writes(), [])
                    self.assertEqual(self.record()['event'], self.event)
                    self.assertEqual(self.record()['state'], 'pending_resource')
        c.fail = 'account/rateLimits/read'
        self.assertEqual(self.deliver(c)['state'], 'blocked')
        self.assertEqual(c.writes(), [])

    def test_pending_event_recovers_once_with_same_identity(self):
        for state in ('idle', 'active'):
            with self.subTest(state=state):
                if self.path.exists(): self.path.unlink()
                c = legacy.FakeClient(state); c.quota = False
                self.deliver(c); before = self.record()
                c.quota = True
                self.assertEqual(self.deliver(c)['state'], 'awaiting_model_ack')
                after = self.record()
                for field in ('event', 'client_id', 'body_sha256', 'created_at'):
                    self.assertEqual(before[field], after[field])
                self.deliver(c)
                self.assertEqual(c.writes(), ['turn/steer'] if state == 'active' else
                                 ['thread/queue/add', 'thread/queue/start'])

    def test_loss_after_add_preserves_queue_then_starts_original_once(self):
        c = legacy.FakeClient(); c.after_add = lambda: setattr(c, 'quota', False)
        self.assertEqual(self.deliver(c)['state'], 'blocked')
        original = self.record(); row = c.rows[0].copy()
        self.assertEqual(original['state'], 'queued')
        for allowed in (False, None):
            c.quota = allowed
            self.assertEqual(self.deliver(c)['state'], 'blocked')
            self.assertEqual(c.rows, [row]); self.assertEqual(self.record(), original)
        c.quota = True
        self.assertEqual(self.deliver(c)['state'], 'awaiting_model_ack')
        self.deliver(c)
        self.assertEqual(c.writes(), ['thread/queue/add', 'thread/queue/start'])
        self.assertEqual(self.record()['client_id'], original['client_id'])

    def test_revoked_binding_blocks_recovery_even_when_quota_returns(self):
        c = legacy.FakeClient(); c.after_add = lambda: setattr(c, 'quota', False)
        self.deliver(c); before = self.record(); c.quota = True
        path = self.base/'session-binding.json'
        for binding in (dict(self.binding, enabled=False),
                        dict(self.binding, thread_id='bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb')):
            path.write_text(json.dumps(binding))
            self.assertEqual(self.deliver(c)['state'], 'blocked')
            self.assertEqual(self.record(), before)
        self.assertEqual(c.writes(), ['thread/queue/add'])

    def test_binding_revoked_during_quota_read_blocks_each_write(self):
        for state in ('idle', 'active'):
            with self.subTest(state=state):
                if self.path.exists(): self.path.unlink()
                (self.base/'session-binding.json').write_text(json.dumps(self.binding))
                c = legacy.FakeClient(state)
                c.after_quota = lambda: (self.base/'session-binding.json').write_text(
                    json.dumps(dict(self.binding, enabled=False)))
                self.assertEqual(self.deliver(c)['state'], 'blocked')
                self.assertEqual(c.writes(), [])

    def test_unknown_start_remains_read_only_through_quota_changes(self):
        c = self.lost_start(); before = self.path.read_bytes()
        reads = c.count('account/rateLimits/read')
        for allowed in (False, None, True):
            c.quota = allowed
            self.assertEqual(self.deliver(c)['state'], 'unknown')
            self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(c.count('account/rateLimits/read'), reads)
        self.assertEqual(c.writes(), ['thread/queue/add', 'thread/queue/start'])
        c.quota = False
        self.history(c)
        self.assertEqual(self.deliver(c)['delivery_state'], 'history_confirmed')

    def test_pending_input_change_requires_reconciliation(self):
        c = legacy.FakeClient(); c.quota = False
        self.deliver(c)
        record = self.record(); record['input_sha256'] = '0' * 64
        self.path.write_text(json.dumps(record)); c.quota = True
        self.assertEqual(self.deliver(c)['state'], 'changed_input')
        self.assertEqual(c.writes(), [])


if __name__ == '__main__': unittest.main(verbosity=2)
