"""Prepared source only; run solely in a separately reviewed credentialless domain.

Pure projection/transport cases and real Store/bootstrap read-only cases are
distinct. No case starts a server, browser, worker or provider.
"""
import copy
import json
import os
import unittest
from unittest.mock import patch

from framework.lite.console_resources import project_resources, validate_resources
from framework.lite.console_transport import ConsoleTransport


def observation():
    return dict(observed_at='2026-12-07T00:00:00Z', consistency_errors=['SECRET_DIAGNOSTIC'],
        state=dict(format='local-state/1', revision=3, operations={'SECRET_OP': {}},
            snapshot=dict(project=dict(id='fixed-project', paused=False, budget='available',
                owner_principals=['SECRET_OWNER']), workers=[dict(id='worker', host_ref='host',
                role_refs=['role'], capabilities=['spec'], credential_ref='SECRET_CREDENTIAL', state='available')],
                assignments=[], work_packages=[dict(id='WP', title='Document', state='paused',
                    blocking_conditions=[{'payload': 'SECRET_BLOCKER'}])],
                checkpoints=[dict(id='checkpoint', wp_ref='WP', unknown_operations=[{'id': 'op', 'intent': 'SECRET_INTENT', 'reconciliation': 'SECRET_RECONCILIATION'}])],
                authorizations=[{'decision_ref': 'SECRET_GRANT'}])))


class ResourceProjectionTests(unittest.TestCase):
    def test_explicit_allowlist_counts_and_static_worker_unknown(self):
        original = observation(); before = copy.deepcopy(original)
        value = project_resources(original, 'fixed-project')
        self.assertEqual(original, before)
        self.assertNotIn('SECRET_', json.dumps(value))
        self.assertEqual(value['consistency_error_count'], 1)
        self.assertEqual(value['workers'][0]['status'], 'unknown')
        self.assertIsNone(value['workers'][0]['authenticated'])
        self.assertIsNone(value['workers'][0]['limited'])
        self.assertEqual(value['tasks'][0]['blocker_count'], 1)
        self.assertFalse(value['tasks'][0]['blockers_known'])
        self.assertEqual(value['checkpoints'][0]['unknown_count'], 1)
        self.assertFalse(value['execution_authorized'])

    def test_existing_runtime_is_observed_without_deriving_admission(self):
        original = observation()
        original['state']['worker_runtime'] = dict(format='worker-runtime/1',
            workers={'worker': dict(status='available', authenticated=False, authorized=False,
                quota_group='shared', resource=dict(agent_tool='cli', model='model', model_provider='provider',
                    credential_ref='SECRET_RUNTIME'), auth_identity='SECRET_IDENTITY')}, groups={'shared': dict(limited=True)})
        value = project_resources(original, 'fixed-project'); worker = value['workers'][0]
        self.assertEqual(worker['status'], 'available')
        self.assertFalse(worker['authenticated']); self.assertFalse(worker['authorized'])
        self.assertTrue(worker['limited']); self.assertFalse(value['execution_authorized'])
        self.assertNotIn('SECRET_', json.dumps(value))

    def test_missing_facts_are_not_zero_or_clear(self):
        original = observation(); del original['consistency_errors']
        original['state']['snapshot']['project'].pop('paused')
        original['state']['snapshot']['work_packages'][0].pop('blocking_conditions')
        original['state']['snapshot']['checkpoints'][0].pop('unknown_operations')
        value = project_resources(original, 'fixed-project')
        self.assertIsNone(value['paused']); self.assertIsNone(value['consistency_error_count'])
        self.assertIsNone(value['tasks'][0]['blocker_count'])
        self.assertIsNone(value['checkpoints'][0]['unknown_count'])
        original['state']['snapshot']['checkpoints'][0]['unknown_operations'] = [{'bad': 'SECRET_PAYLOAD'}]
        self.assertIsNone(project_resources(original, 'fixed-project')['checkpoints'][0]['unknown_count'])

    def test_fixed_project_duplicate_and_primary_bounds_fail_closed(self):
        with self.assertRaises(ValueError):
            project_resources(observation(), 'other-project')
        for rows in [[dict(id='same'), dict(id='same')], [dict(id=str(i)) for i in range(129)]]:
            original = observation(); original['state']['snapshot']['workers'] = rows
            with self.assertRaises(ValueError):
                project_resources(original, 'fixed-project')

    def test_blocker_display_is_bounded_without_losing_total(self):
        original = observation(); original['state']['snapshot']['work_packages'][0]['blocking_conditions'] = ['blocked'] * 100
        task = project_resources(original, 'fixed-project')['tasks'][0]
        self.assertEqual(task['blocker_count'], 100); self.assertEqual(len(task['blockers']), 20)

    def test_transport_schema_refuses_extra_private_and_false_authority(self):
        value = project_resources(observation(), 'fixed-project')
        for target, key, content in [('top', 'operations', {}), ('worker', 'credential_ref', 'secret'),
                                     ('top', 'execution_authorized', True), ('top', 'revision', True)]:
            bad = copy.deepcopy(value); row = bad if target == 'top' else bad['workers'][0]; row[key] = content
            with self.assertRaises(ValueError):
                validate_resources(bad)


class ResourceTransportTests(unittest.TestCase):
    def setUp(self):
        self.calls = []; self.value = project_resources(observation(), 'fixed-project'); self.fail = False
        self.transport = ConsoleTransport(controller=self, origin='http://127.0.0.1:18743',
            capability='ab' * 32, resources={'/': b'fixture'})

    def handle(self, action, payload):
        self.calls.append((action, payload))
        if self.fail:
            raise ValueError('SECRET_ERROR')
        return copy.deepcopy(self.value)

    def post(self, payload=None):
        body = json.dumps(dict(action='resource-status', payload={} if payload is None else payload)).encode()
        return self.transport.handle_request('POST', '/api/flow', [('Host', '127.0.0.1:18743'),
            ('Origin', 'http://127.0.0.1:18743'), ('Authorization', 'Bearer ' + 'ab' * 32),
            ('Content-Type', 'application/json'), ('Content-Length', str(len(body)))], body)

    def test_exact_read_action_works_during_transport_unknown_without_latch_change(self):
        self.transport.mark_delivery_unknown()
        response = self.post(); self.assertEqual(response['status'], 200)
        self.assertFalse(response['mutation_possible'])
        self.assertEqual(json.loads(response['body'])['result'], self.value)
        self.assertTrue(self.transport._blocked)

    def test_failed_read_and_invalid_payload_never_create_mutation_unknown(self):
        self.fail = True; response = self.post()
        self.assertEqual(response['status'], 409); self.assertFalse(self.transport._blocked)
        self.assertNotIn(b'SECRET', response['body'])
        self.assertEqual(self.post({'root': '/private'})['status'], 400)
        self.assertEqual(len(self.calls), 1)


@unittest.skipUnless(os.environ.get('V4_TEST_CONSOLE_RESOURCES') == '1',
                     'requires exact separately reviewed test domain; selector is not admission')
class ResourceStoreTests(unittest.TestCase):
    def setUp(self):
        # Existing real Store fixture; imported only within the admitted harness.
        import test_bootstrap as fixture
        fixture.ConsoleBootstrapTests.setUp(self)
        self.controller = fixture.ConsoleBootstrapTests.bootstrap(self, fresh=True)

    def test_real_registration_visible_without_changing_original_store_or_inputs(self):
        import test_lite_intake as intake
        first = self.controller.handle('resource-status', {})
        draft = self.controller.handle('draft', copy.deepcopy(intake.REQUEST))
        self.controller.handle('register', dict(handle=draft['handle'], confirm=True))
        before = self.state_path.read_bytes(); provenance = self.controller.original_provenance()
        files = {p.name: p.read_bytes() for p in self.artifacts.iterdir()}
        result = self.controller.handle('resource-status', {})
        self.assertEqual(result['project_id'], self.project)
        self.assertGreater(result['revision'], first['revision'])
        self.assertIn(draft['wp_id'], [row['id'] for row in result['tasks']])
        self.assertEqual(before, self.state_path.read_bytes())
        self.assertEqual(provenance, self.controller.original_provenance())
        self.assertEqual(files, {p.name: p.read_bytes() for p in self.artifacts.iterdir()})

    def test_authority_drift_between_reads_refuses_projection(self):
        raw = self.state_path.read_bytes()
        with patch.object(self.controller, '_authority_bytes', side_effect=[raw, raw + b'\n']):
            with self.assertRaisesRegex(ValueError, 'changed'):
                self.controller.handle('resource-status', {})
        self.assertEqual(raw, self.state_path.read_bytes())
