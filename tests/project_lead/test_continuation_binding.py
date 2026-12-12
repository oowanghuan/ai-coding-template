"""Binding revocation races for both continuation authorization modes; fake IPC."""
import copy
import json
import unittest

import continuation as c
import test_continuation as legacy
import test_goal_continuation as goal


class BindingAdmissionCases:
    api = legacy.PulseTests.api
    run_pulse = legacy.PulseTests.run_pulse
    ack = legacy.PulseTests.ack
    advance = legacy.PulseTests.advance

    def change_during_read(self, change, read_number):
        original = self.client.call
        reads = 0
        async def call(method, params):
            nonlocal reads
            result = await original(method, params)
            if method == 'account/rateLimits/read':
                reads += 1
                if reads == read_number:
                    c.atomic(self.base/'session-binding.json', dict(self.binding, **change))
            return result
        self.client.call = call

    def records(self):
        return {p.name: p.read_bytes() for p in (self.base/'continuations').glob('*.json')}

    def report(self, scenario):
        names = self.client.writes()
        print(json.dumps({'binding_admission_probe': {
            'mode': self.mode, 'scenario': scenario,
            'writes': {name: names.count(name) for name in
                       ('thread/queue/add', 'thread/queue/start', 'turn/steer')},
            'queued_rows': len(self.client.rows)}}), flush=True)

    def test_revocation_during_quota_before_new_add(self):
        self.change_during_read(self.change, 1)
        result = self.run_pulse(); self.report('quota_read_changes_binding_before_add')
        self.assertEqual(result['state'], 'blocked')
        self.assertEqual(self.client.writes(), [])
        self.assertEqual(self.records(), {})

    def test_revocation_during_quota_before_same_run_start(self):
        self.change_during_read(self.change, 2)
        result = self.run_pulse(); self.report('quota_read_changes_binding_after_add')
        self.assertEqual(result['state'], 'blocked')
        self.assertEqual(self.client.writes(), ['thread/queue/add'])
        self.assertEqual(len(self.client.rows), 1)
        self.assertEqual(json.loads(next(iter(self.records().values())))['delivery_state'], 'queued')

    def test_revocation_during_quota_before_recovered_start(self):
        self.client.after_add = lambda: setattr(self.client, 'status', 'active')
        self.assertEqual(self.run_pulse()['state'], 'queued')
        self.client.status = 'idle'; self.client.after_add = None
        before = self.records(); rows = copy.deepcopy(self.client.rows)
        self.change_during_read(self.change, 1)
        result = self.run_pulse(); self.report('quota_read_changes_binding_before_recovered_start')
        self.assertEqual(result['state'], 'blocked')
        self.assertEqual(self.records(), before); self.assertEqual(self.client.rows, rows)
        self.assertEqual(self.client.writes(), ['thread/queue/add'])

    def test_revocation_after_quota_at_final_thread_read(self):
        original = self.client.call
        quota_read = False
        async def call(method, params):
            nonlocal quota_read
            result = await original(method, params)
            if method == 'account/rateLimits/read': quota_read = True
            if quota_read and method == 'thread/read':
                c.atomic(self.base/'session-binding.json', dict(self.binding, **self.change))
            return result
        self.client.call = call
        self.run_pulse(); self.report('binding_changes_after_quota_before_write')
        self.assertEqual(self.client.writes(), [])

    def test_quota_loss_recovery_and_unknown_start_do_not_replay(self):
        # Both goal and legacy modes must use the same resource contract.
        for allowed in (False, None):
            self.client.quota = allowed; self.quota = allowed
            self.assertEqual(self.run_pulse()['state'], 'blocked')
            self.report('quota_' + str(allowed) + '_before_add')
            self.assertEqual(self.client.writes(), [])
        self.client.quota = True; self.quota = True
        def lose_quota(): self.client.quota = False; self.quota = False
        self.client.after_add = lose_quota
        self.assertEqual(self.run_pulse()['delivery_state'], 'queued')
        before = self.records(); rows = copy.deepcopy(self.client.rows)
        self.report('quota_lost_after_add')
        self.assertEqual(self.client.writes(), ['thread/queue/add'])
        self.client.quota = None; self.quota = None
        self.assertEqual(self.run_pulse()['state'], 'blocked')
        self.assertEqual(self.records(), before); self.assertEqual(self.client.rows, rows)
        self.client.quota = True; self.quota = True; self.client.after_add = None
        self.client.fail = 'start'
        with self.assertRaises(TimeoutError): self.run_pulse()
        unknown = self.records()
        for allowed in (False, None, True):
            self.client.quota = allowed; self.quota = allowed
            self.assertEqual(self.run_pulse()['state'], 'unknown_or_queued')
            self.assertEqual(self.records(), unknown)
        self.report('recovered_start_unknown_never_retried')
        self.assertEqual(self.client.writes(), ['thread/queue/add', 'thread/queue/start'])

    def test_valid_recovery_starts_original_event_once(self):
        def lose_quota(): self.client.quota = False; self.quota = False
        self.client.after_add = lose_quota
        self.run_pulse(); original = next(iter(self.records().values()))
        self.client.quota = True; self.quota = True; self.client.after_add = None
        self.assertEqual(self.run_pulse()['state'], 'awaiting_ack')
        self.assertEqual(self.run_pulse()['state'], 'awaiting_ack')
        self.report('quota_recovered_valid_binding_original_start_once')
        after = json.loads(next(iter(self.records().values()))); before = json.loads(original)
        for field in ('event', 'client_id', 'input_sha256'): self.assertEqual(after[field], before[field])
        self.assertEqual(self.client.writes(), ['thread/queue/add', 'thread/queue/start'])

    def edited_during_quota(self, recover):
        if recover:
            self.client.after_add = lambda: setattr(self.client, 'status', 'active')
            self.assertEqual(self.run_pulse()['state'], 'queued')
            self.client.status = 'idle'; self.client.after_add = None
        original = self.client.call
        async def call(method, params):
            result = await original(method, params)
            if method == 'account/rateLimits/read' and self.client.rows:
                self.client.rows[0]['input'] = [{'type':'text','text':'changed during quota read'}]
            return result
        self.client.call = call
        with self.assertRaisesRegex(ValueError, 'content mismatch'): self.run_pulse()
        self.report('input_changed_during_quota_' + ('recovered' if recover else 'same_run'))
        self.assertEqual(self.client.writes(), ['thread/queue/add'])
        self.assertEqual(json.loads(next(iter(self.records().values())))['delivery_state'], 'queued')

    def test_same_run_queue_edit_during_quota_never_starts(self):
        self.edited_during_quota(False)

    def test_recovered_queue_edit_during_quota_never_starts(self):
        self.edited_during_quota(True)


class LegacyDisableTests(BindingAdmissionCases, unittest.TestCase):
    mode = 'legacy_disabled'; change = {'enabled': False}
    setUp = legacy.PulseTests.setUp


class LegacyRebindTests(BindingAdmissionCases, unittest.TestCase):
    mode = 'legacy_rebound'; change = {'thread_id': 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'}
    setUp = legacy.PulseTests.setUp


class GoalDisableTests(BindingAdmissionCases, unittest.TestCase):
    mode = 'goal_disabled'; change = {'enabled': False}
    setUp = goal.GoalTests.setUp


class GoalRebindTests(BindingAdmissionCases, unittest.TestCase):
    mode = 'goal_rebound'; change = {'thread_id': 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'}
    setUp = goal.GoalTests.setUp


if __name__ == '__main__': unittest.main(verbosity=2)
