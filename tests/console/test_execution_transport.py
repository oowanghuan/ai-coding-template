"""Prepared fake-controller dispatch cases only; NOT RUN, no runtime admission."""
import copy
import json
import unittest

from framework.lite.console_transport import ConsoleTransport


HANDLE = 'b' * 32
TOKEN = 'c' * 64
ORIGIN = 'http://127.0.0.1:18765'


def projection():
    return dict(format='lite-console-execution/1', source='synthetic_fixture', project_id='fixture',
        handle=HANDLE, wp_id='WP-FIXTURE', configured=True, stage='ready', reconciliation_required=False,
        invocation_available=True, can_execute=True, delivery=dict(submitted=False, exported=False, sha256=None),
        engineering_accepted=False, provider_live=False, execution_admission='not_asserted')


class ExecutionTransportTests(unittest.TestCase):
    def setUp(self):
        self.calls = []; self.result = projection(); self.fail = False
        outer = self
        class Controller:
            def handle(self, action, payload):
                outer.calls.append((action, copy.deepcopy(payload)))
                if outer.fail:
                    raise ValueError('/private/operation outcome')
                return copy.deepcopy(outer.result)
        self.transport = ConsoleTransport(controller=Controller(), origin=ORIGIN, capability=TOKEN, resources={'/': b'fixture'})

    def post(self, action, payload, token=TOKEN):
        raw = json.dumps(dict(action=action, payload=payload)).encode()
        return self.transport.handle_request('POST', '/api/flow', [('Host', ORIGIN.split('//')[1]),
            ('Origin', ORIGIN), ('Authorization', 'Bearer ' + token), ('Content-Type', 'application/json'),
            ('Content-Length', str(len(raw)))], raw)

    def test_read_and_one_confirmed_execution_have_distinct_mutation_metadata(self):
        read = self.post('execution-status', dict(handle=HANDLE)); self.assertEqual(read['status'], 200)
        self.assertFalse(read['mutation_possible'])
        run = self.post('execute-fixture', dict(handle=HANDLE, confirm=True)); self.assertEqual(run['status'], 200)
        self.assertTrue(run['mutation_possible']); self.assertEqual(len(self.calls), 2)
        self.assertNotIn('mutation_possible', json.loads(run['body']))
        self.assertFalse(json.loads(run['body'])['result']['engineering_accepted'])

    def test_browser_cannot_supply_trusted_parameters_or_ingress_and_authentication_still_applies(self):
        for field in ('actor', 'path', 'content', 'command', 'invoke', 'worker_id', 'session_id', 'pins'):
            response = self.post('execute-fixture', dict(handle=HANDLE, confirm=True, **{field: 'injection'}))
            self.assertEqual(response['status'], 400); self.assertFalse(response['mutation_possible'])
        self.assertEqual(self.post('configure_fixture_execution', dict(handle=HANDLE))['status'], 400)
        self.assertEqual(self.post('execute-fixture', dict(handle=HANDLE, confirm=False))['status'], 400)
        self.assertEqual(self.post('execute-fixture', dict(handle=HANDLE, confirm=True), token='d' * 64)['status'], 403)
        self.assertEqual(self.calls, [])

    def test_failed_read_does_not_poison_execution_but_unknown_write_is_sticky(self):
        self.fail = True
        read = self.post('execution-status', dict(handle=HANDLE)); self.assertEqual(read['status'], 409)
        self.assertFalse(read['mutation_possible']); self.assertNotIn(b'/private/', read['body'])
        self.fail = False
        self.assertEqual(self.post('execute-fixture', dict(handle=HANDLE, confirm=True))['status'], 200)
        self.fail = True
        write = self.post('execute-fixture', dict(handle=HANDLE, confirm=True)); self.assertTrue(write['mutation_possible'])
        self.fail = False
        read = self.post('execution-status', dict(handle=HANDLE)); value = json.loads(read['body'])['result']
        self.assertTrue(value['reconciliation_required']); self.assertFalse(value['can_execute'])
        calls = len(self.calls)
        blocked = self.post('execute-fixture', dict(handle=HANDLE, confirm=True))
        self.assertEqual(blocked['status'], 409); self.assertFalse(blocked['mutation_possible']); self.assertEqual(len(self.calls), calls)

    def test_malformed_acceptance_private_fields_and_contradictions_never_cross_dispatch(self):
        for update in (dict(engineering_accepted=True), dict(provider_live=True), dict(actor='private'),
                       dict(execution_admission='admitted'), dict(stage='exported'),
                       dict(delivery=dict(submitted=True, exported=False, sha256=None)),
                       dict(configured=False, can_execute=True),
                       dict(stage='exported', delivery=dict(submitted=True, exported=True, sha256='e' * 64), can_execute=True)):
            self.result = dict(projection(), **update)
            response = self.post('execution-status', dict(handle=HANDLE))
            self.assertEqual(response['status'], 409); self.assertFalse(response['mutation_possible'])
            self.assertNotIn(b'private', response['body'])
