"""Prepared only, NOT RUN: real fixture bootstrap + HTTP dispatch quality reads."""
import hashlib
import json
import os
import unittest
from unittest.mock import patch

import test_bootstrap as fixture
import test_lite_intake as intake
from framework.lite.console_transport import ConsoleTransport


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'independent admission required; NOT RUN')
class QualityBridgeTests(unittest.TestCase):
    setUp = fixture.ConsoleBootstrapTests.setUp
    bootstrap = fixture.ConsoleBootstrapTests.bootstrap
    request = fixture.ConsoleBootstrapTests.request
    confirm = staticmethod(fixture.ConsoleBootstrapTests.confirm)

    def registered(self):
        controller = self.bootstrap(fresh=True)
        flow = controller.handle('draft', intake.REQUEST)
        self.confirm(controller, 'register')
        return controller, flow['handle']

    def transport(self, controller):
        return ConsoleTransport(controller=controller, origin='http://127.0.0.1:8765', capability='a' * 64,
                                resources={'/': b'fixture'})

    @staticmethod
    def post(transport, action, payload):
        raw = json.dumps(dict(action=action, payload=payload)).encode()
        return transport.handle_request('POST', '/api/flow', [('Host', '127.0.0.1:8765'),
            ('Origin', 'http://127.0.0.1:8765'), ('Authorization', 'Bearer ' + 'a' * 64),
            ('Content-Type', 'application/json'), ('Content-Length', str(len(raw)))], raw)

    def test_real_registration_http_quality_missing_preserves_authority_and_original_inputs(self):
        controller, handle = self.registered()
        before = self.state_path.read_bytes(); original = controller.original_provenance()
        response = self.post(self.transport(controller), 'quality-status', dict(handle=handle))
        self.assertEqual(response['status'], 200); self.assertFalse(response['mutation_possible'])
        view = json.loads(response['body'])['result']
        self.assertEqual(view['registration_operation_id'], original['inputs']['registration']['operation_id'])
        self.assertTrue(all(x['state'] == 'missing' for x in view['stages'].values()))
        self.assertIsNone(view['counts']); self.assertEqual(view['engineering_acceptance'], 'not_verified')
        self.assertEqual(before, self.state_path.read_bytes()); self.assertEqual(original, controller.original_provenance())
        self.assertIn('expected_revision', original['inputs']['registration'])
        for secret in (str(self.root), str(self.artifacts), 'fixture-owner'):
            self.assertNotIn(secret, response['body'].decode())

    def test_trusted_observation_stale_after_real_authorization_is_not_reused(self):
        controller, handle = self.registered()
        view = controller.provide_quality_observation(handle=handle,
            authority_sha256=hashlib.sha256(self.state_path.read_bytes()).hexdigest())
        self.assertEqual(view['store_task_state'], 'planned')
        controller.provide_authorization(handle=handle, original_request=self.request(controller))
        self.confirm(controller, 'authorize')
        transport = self.transport(controller)
        response = self.post(transport, 'quality-status', dict(handle=handle))
        self.assertEqual(response['status'], 409); self.assertFalse(response['mutation_possible'])
        status = self.post(transport, 'status', dict(handle=handle))
        self.assertEqual(status['status'], 200)
        self.assertFalse(json.loads(status['body'])['result']['reconciliation_required'])
        # A fresh trusted byte observation is explicit, never a browser retry of a write.
        controller.provide_quality_observation(handle=handle,
            authority_sha256=hashlib.sha256(self.state_path.read_bytes()).hexdigest())
        self.assertEqual(self.post(transport, 'quality-status', dict(handle=handle))['status'], 200)

    def test_quality_does_not_clear_existing_transport_unknown_and_has_no_privileged_ingress(self):
        controller, handle = self.registered(); transport = self.transport(controller)
        transport.mark_delivery_unknown()
        self.assertEqual(self.post(transport, 'quality-status', dict(handle=handle))['status'], 200)
        status = json.loads(self.post(transport, 'status', dict(handle=handle))['body'])['result']
        self.assertTrue(status['reconciliation_required']); self.assertEqual(status['writable_phase'], 'none')
        for action, payload in [('quality-status', dict(handle=handle, artifacts={})),
                                ('provide_quality_observation', dict(handle=handle)),
                                ('quality-status', dict(handle='f' * 32))]:
            result = self.post(transport, action, payload)
            self.assertNotEqual(result['status'], 200); self.assertFalse(result['mutation_possible'])

    def test_wrong_pins_authority_changes_and_linked_authority_are_rejected(self):
        controller, handle = self.registered()
        before = self.state_path.read_bytes()
        with self.assertRaises(ValueError):
            controller.provide_quality_observation(handle=handle, authority_sha256='f' * 64)
        original_read = controller._authority_bytes
        with patch.object(controller, '_authority_bytes', side_effect=[before, before + b' ']):
            with self.assertRaises(ValueError): controller.handle('quality-status', dict(handle=handle))
        self.assertEqual(self.state_path.read_bytes(), before)
        target = self.root.parent / 'linked-state'; target.write_bytes(before)
        self.state_path.unlink(); self.state_path.symlink_to(target)
        with self.assertRaises((ValueError, OSError)):
            controller.handle('quality-status', dict(handle=handle))
