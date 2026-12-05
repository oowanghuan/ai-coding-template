"""Prepared SOURCE ONLY: no methods in this file have been executed.

Both groups use the existing installed Git/Store/ConsoleBootstrap fixture. The
fault group dispatches real claim/prepare only and raises before runner.run;
it is NOT a real runner success. The separate real-runner group additionally
requires exact independent admission of the existing nested synthetic runner.
Its sysctl policy is NOT admitted by old V4_OUTER_SEATBELT or these environment
flags. A future reviewed harness must provide the tests/local, worker_demo and
console fixture imports, record real evidence and explicitly opt into its group.
No provider, HTTP server, browser, collector, Gate or signature is introduced.
"""
import base64
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import test_bootstrap as fixture
import test_lite_intake as intake
from framework.core.protocol import load_json
from framework.lite.console_execution import execute_fixture_operation
from framework.lite.delivery import extract_document_delivery
from framework.local.storage import atomic_json

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = b'Welcome to the explicitly bounded synthetic console task.\n'
CONTENT = EXPECTED.decode('utf-8')
OUTPUT = 'docs/welcome.md'
EXPECTED_SHA = hashlib.sha256(EXPECTED).hexdigest()
DEFAULT_INVOKE = object()


class _ExecutionFixture(unittest.TestCase):
    bootstrap = fixture.ConsoleBootstrapTests.bootstrap
    request = fixture.ConsoleBootstrapTests.request
    confirm = staticmethod(fixture.ConsoleBootstrapTests.confirm)

    def setUp(self):
        fixture.ConsoleBootstrapTests.setUp(self)
        sample = load_json(ROOT / 'examples/protocol/in-progress.json')
        worker = copy.deepcopy(sample['workers'][0])
        worker.update(principal='console-synthetic-author', role_refs=['role-owner'],
                      capabilities=['spec'], state='available')
        provider = next(row for row in sample['providers'] if row['id'] == worker['provider_ref'])
        session = copy.deepcopy(next(row for row in sample['sessions'] if row['worker_ref'] == worker['id']))
        self.worker_id = worker['id']; self.session_id = session['id']; self.actor = worker['principal']
        state = self.store.inspect()['state']
        # Synthetic protocol metadata only, matching test_lite_delivery's
        # existing fixture. No provider account, CLI or external resource exists.
        self.store.change('register-worker', dict(worker=worker, provider=provider,
            host=state['snapshot']['hosts'][0], session=session), 'fixture-owner', state['revision'], 'fixture-worker')
        self.controller = self.bootstrap(fresh=True)
        draft = self.controller.handle('draft', copy.deepcopy(intake.REQUEST))
        self.handle = draft['handle']; self.wp_id = draft['wp_id']
        self.confirm(self.controller, 'register')
        self.calls = []

    def state(self):
        return self.store.inspect()['state']

    def authorize(self):
        original = self.request(self.controller)
        self.controller.provide_authorization(handle=self.handle, original_request=original)
        self.confirm(self.controller, 'authorize')
        return original

    def invoke_without_runner(self, invocation):
        self.calls.append(copy.deepcopy(invocation))
        if invocation['request']['step'] == 'run':
            raise RuntimeError('synthetic fault BEFORE runner invocation; no process launched')
        return execute_fixture_operation(invocation)

    def invoke_real_runner(self, invocation):
        self.calls.append(copy.deepcopy(invocation))
        return execute_fixture_operation(invocation)

    def configure(self, controller=None, invoke=DEFAULT_INVOKE, **changes):
        target = self.controller if controller is None else controller
        arguments = dict(worker_id=self.worker_id, session_id=self.session_id, actor=self.actor,
            path=OUTPUT, content=CONTENT, invoke=self.invoke_without_runner if invoke is DEFAULT_INVOKE else invoke,
            lease_seconds=180, timeout=20)
        arguments.update(changes)
        return target.configure_fixture_execution(**arguments)

    def execute(self, controller=None, **payload):
        target = self.controller if controller is None else controller
        return target.handle('execute-fixture', dict(handle=self.handle, confirm=True, **payload))

    def status(self, controller=None):
        target = self.controller if controller is None else controller
        return target.handle('execution-status', dict(handle=self.handle))

    def reopen(self):
        self.controller.close()
        self.controller = self.bootstrap()
        return self.controller

    def private_chain(self):
        return {path.name: path.read_bytes() for path in self.artifacts.iterdir() if path.is_file()}

    def original_operation(self, step):
        rows = [row['request'] for row in self.calls if row['request']['step'] == step]
        self.assertEqual(len(rows), 1)
        return copy.deepcopy(rows[0])

    def export_request(self):
        original = self.controller.original_provenance()['inputs']
        submitted = self.original_operation('submit')
        return dict(registration={key: copy.deepcopy(original['registration'][key]) for key in ('operation_id', 'payload')},
            authorization={key: copy.deepcopy(original['authorization'][key]) for key in ('operation_id', 'payload')},
            submission={key: submitted[key] for key in ('operation_id', 'payload')})

    def assert_not_accepted(self, status):
        self.assertEqual(status['format'], 'lite-console-execution/1')
        self.assertEqual(status['source'], 'synthetic_fixture')
        self.assertEqual(status['project_id'], self.project)
        self.assertEqual(status['handle'], self.handle)
        self.assertEqual(status['wp_id'], self.wp_id)
        self.assertFalse(status['engineering_accepted']); self.assertFalse(status['provider_live'])
        self.assertEqual(status['execution_admission'], 'not_asserted')
        text = json.dumps(status)
        for private in (str(self.root), str(self.artifacts), self.actor, CONTENT,
                        'payload', 'credentials', 'decision_ref', 'original_request'):
            self.assertNotIn(private, text)

    def assert_unknown_survives_reopen(self):
        status = self.status(); self.assert_not_accepted(status)
        self.assertTrue(status['reconciliation_required']); self.assertFalse(status['can_execute'])
        original = self.controller.original_provenance()
        original_chain = self.private_chain(); authority = self.state_path.read_bytes(); count = len(self.calls)
        self.reopen()
        self.assertEqual(self.controller.original_provenance(), original)
        self.assertTrue(self.status()['reconciliation_required'])
        self.assertFalse(self.status()['invocation_available'])
        self.assertFalse(self.status()['can_execute'])
        self.configure()
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual(len(self.calls), count)
        self.assertTrue(self.status()['reconciliation_required'])
        self.assertEqual(self.state_path.read_bytes(), authority)
        # Trusted rebind cannot rewrite any previous immutable request version.
        for name, raw in original_chain.items():
            if name.startswith('request-'): self.assertEqual((self.artifacts / name).read_bytes(), raw)


@unittest.skipUnless(os.environ.get('V4_ADMITTED_CONSOLE_EXECUTION_FIXTURE') == '1',
                     'SOURCE ONLY; requires newly reviewed fixture harness, NOT the failed M5 profile')
class ExecutionPreflightAndFaultTests(_ExecutionFixture):
    """Actual Store/prepare plus explicit injected faults; runner is never called."""

    def test_unconfigured_status_and_missing_invocation_never_start_a_worker(self):
        before = self.state_path.read_bytes()
        status = self.status(); self.assertEqual(status['stage'], 'not_configured')
        self.assertFalse(status['configured']); self.assertFalse(status['can_execute'])
        self.assert_not_accepted(status)
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())
        self.authorize()
        for value in (None, True, 'admitted'):
            with self.subTest(invoke=value), self.assertRaises((ValueError, TypeError)):
                self.configure(invoke=value)
        self.assertEqual(self.calls, [])

    def test_configuration_cannot_replace_original_registration_or_grant(self):
        before = self.state_path.read_bytes()
        try:
            self.configure()
        except ValueError:
            pass  # Refuse either at configuration or execute admission.
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())
        self.assertFalse(self.state()['deliveries'])

    def test_original_authorization_and_fixed_configuration_do_not_execute_by_themselves(self):
        self.authorize(); flow = self.controller.original_provenance()['inputs']
        before = self.state_path.read_bytes(); self.configure()
        self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())
        self.assertEqual(self.controller.original_provenance()['inputs'], flow)
        status = self.status(); self.assertEqual(status['stage'], 'ready')
        self.assertTrue(status['configured']); self.assertTrue(status['invocation_available'])
        self.assert_not_accepted(status)
        self.assertIn('execution', self.controller.original_provenance())

    def test_ready_reopen_keeps_original_binding_but_never_recreates_invocation(self):
        self.authorize(); self.configure()
        original = self.controller.original_provenance(); before = self.state_path.read_bytes()
        self.reopen()
        status = self.status()
        self.assertEqual(status['stage'], 'ready'); self.assertTrue(status['configured'])
        self.assertFalse(status['invocation_available']); self.assertFalse(status['can_execute'])
        self.assertFalse(status['reconciliation_required'])
        self.assertEqual(self.controller.original_provenance(), original)
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())
        self.configure()
        self.assertTrue(self.status()['can_execute']); self.assertEqual(self.calls, [])

    def test_valid_hash_chain_cannot_downgrade_execution_v2_to_legacy_v1_tail(self):
        self.authorize(); self.configure()
        original = self.controller.original_provenance()
        self.controller.close()
        before = self.state_path.read_bytes(); retained = self.private_chain()
        head_path = self.artifacts / 'head.json'
        head = json.loads(head_path.read_bytes())
        prior_path = self.artifacts / ('request-%08d.json' % head['sequence'])
        self.assertEqual(hashlib.sha256(prior_path.read_bytes()).hexdigest(), head['sha256'])
        self.assertEqual(json.loads(prior_path.read_bytes())['inputs']['format'], 'console-bootstrap-inputs/2')
        self.assertEqual(original['inputs']['format'], 'console-flow-inputs/1')
        sequence = head['sequence'] + 1
        forged = dict(format='console-input-version/1', sequence=sequence,
                      previous_sha256=head['sha256'], inputs=copy.deepcopy(original['inputs']))
        raw = (json.dumps(forged, sort_keys=True, separators=(',', ':')) + '\n').encode()
        tail = self.artifacts / ('request-%08d.json' % sequence)
        with tail.open('xb') as stream: stream.write(raw)
        tail.chmod(0o600)
        atomic_json(head_path, dict(format='console-input-head/1', sequence=sequence,
                                   sha256=hashlib.sha256(raw).hexdigest()))
        # Both links/digests and sequence enumeration are valid. Recovery must
        # reject the semantic downgrade, not merely a broken hash or extra file.
        changed_head = head_path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'downgraded original input history'):
            self.bootstrap()
        self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())
        self.assertEqual(tail.read_bytes(), raw); self.assertEqual(head_path.read_bytes(), changed_head)
        for name, data in retained.items():
            if name.startswith('request-'): self.assertEqual((self.artifacts / name).read_bytes(), data)

    def test_browser_cannot_supply_execution_configuration_or_change_original_handle(self):
        self.authorize(); self.configure(); before = self.state_path.read_bytes()
        for key, value in [('actor', self.actor), ('path', OUTPUT), ('content', CONTENT),
                ('worker_id', self.worker_id), ('session_id', self.session_id),
                ('invoke', True), ('command', ['/bin/sh']), ('pins', {}), ('oracle', {}), ('grant', {})]:
            with self.subTest(key=key), self.assertRaises(ValueError): self.execute(**{key: value})
        for payload in [dict(handle='f' * 32, confirm=True), dict(handle=self.handle, confirm=1),
                        dict(handle=self.handle, confirm=False), dict(handle=self.handle)]:
            with self.assertRaises(ValueError): self.controller.handle('execute-fixture', payload)
        with self.assertRaises(ValueError): self.controller.handle('configure_fixture_execution', dict(handle=self.handle))
        self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())

    def test_foreign_worker_session_actor_path_and_changed_configuration_fail_closed(self):
        self.authorize(); self.configure(); original = self.controller.original_provenance()
        for changes in [dict(worker_id='foreign-worker'), dict(session_id='foreign-session'),
                        dict(actor='foreign-actor'), dict(path='docs/not-allowed.md'), dict(content='replacement')]:
            with self.subTest(changes=changes), self.assertRaises(ValueError): self.configure(**changes)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.controller.original_provenance(), original)

    def test_owner_pause_and_revoked_grant_cannot_reach_invocation(self):
        self.authorize(); self.configure(); original = self.state()
        for update in ['pause', 'revoke']:
            state = copy.deepcopy(original)
            if update == 'pause': state['snapshot']['project']['paused'] = True
            else: state['snapshot']['authorizations'][-1]['state'] = 'revoked'
            atomic_json(self.state_path, state)
            before = self.state_path.read_bytes()
            with self.subTest(update=update), self.assertRaises(ValueError): self.execute()
            self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())
        atomic_json(self.state_path, original)

    def test_expired_authorization_and_absent_role_cannot_reach_invocation(self):
        self.authorize(); self.configure(); original = self.state()
        for update in ['expiry', 'role']:
            state = copy.deepcopy(original)
            if update == 'expiry':
                state['snapshot']['authorizations'][-1]['expires_at'] = (datetime.now(timezone.utc) - timedelta(seconds=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
            else:
                next(w for w in state['snapshot']['workers'] if w['id'] == self.worker_id)['role_refs'] = []
            atomic_json(self.state_path, state)
            before = self.state_path.read_bytes()
            with self.subTest(update=update), self.assertRaises(ValueError): self.execute()
            self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())
        atomic_json(self.state_path, original)

    def test_unknown_before_claim_is_preserved_and_not_reissued_on_reopen(self):
        self.authorize()
        def unavailable(invocation):
            self.calls.append(copy.deepcopy(invocation))
            raise OSError('synthetic unknown before invocation; absence is not no-effect proof')
        self.configure(invoke=unavailable)
        with self.assertRaises(OSError): self.execute()
        self.assertEqual(len(self.calls), 1); self.assertFalse(self.state()['snapshot']['assignments'])
        self.assert_unknown_survives_reopen()

    def test_lost_claim_response_preserves_real_receipt_and_never_reclaims(self):
        self.authorize()
        def lost(invocation):
            self.calls.append(copy.deepcopy(invocation))
            execute_fixture_operation(invocation)
            raise OSError('synthetic lost response AFTER actual claim commit')
        self.configure(invoke=lost)
        with self.assertRaises(OSError): self.execute()
        request = self.original_operation('claim')
        self.assertEqual(self.state()['operations'][request['operation_id']]['status'], 'committed')
        self.assertEqual(len(self.state()['snapshot']['assignments']), 1)
        self.assert_unknown_survives_reopen()

    def test_lost_prepare_response_retains_real_worktree_without_running(self):
        self.authorize()
        def lost(invocation):
            self.calls.append(copy.deepcopy(invocation))
            result = execute_fixture_operation(invocation)
            if invocation['request']['step'] == 'prepare':
                raise OSError('synthetic lost response AFTER actual worktree preparation')
            return result
        self.configure(invoke=lost)
        with self.assertRaises(OSError): self.execute()
        self.assertEqual([r['request']['step'] for r in self.calls], ['claim', 'prepare'])
        workspace = next(iter(self.state()['workspaces'].values()))
        self.assertEqual(workspace['state'], 'prepared'); self.assertIsNone(workspace['run'])
        self.assertTrue((self.root / workspace['path']).is_dir())
        self.assert_unknown_survives_reopen()

    def test_fake_run_fault_is_not_real_runner_success_or_permission_to_retry(self):
        self.authorize(); self.configure()
        with self.assertRaisesRegex(RuntimeError, 'BEFORE runner'): self.execute()
        self.assertEqual([r['request']['step'] for r in self.calls], ['claim', 'prepare', 'run'])
        workspace = next(iter(self.state()['workspaces'].values()))
        self.assertEqual(workspace['state'], 'prepared'); self.assertIsNone(workspace['run'])
        self.assertEqual(self.state()['deliveries'], {})
        self.assert_unknown_survives_reopen()

    def test_invoke_self_reported_success_without_actual_store_effect_is_refused(self):
        self.authorize()
        def fabricated(invocation):
            self.calls.append(copy.deepcopy(invocation))
            return dict(passed=True, accepted=True, operation_id=invocation['request']['operation_id'])
        self.configure(invoke=fabricated)
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual(len(self.calls), 1); self.assertEqual(self.state()['deliveries'], {})
        self.assert_unknown_survives_reopen()

    def test_failed_attempt_persistence_happens_before_invocation(self):
        self.authorize(); self.configure(); before = self.state_path.read_bytes()
        with patch.object(self.controller, '_preserve', side_effect=OSError('synthetic failed durable append')):
            with self.assertRaises(OSError): self.execute()
        self.assertEqual(self.calls, []); self.assertEqual(before, self.state_path.read_bytes())


@unittest.skipUnless(os.environ.get('V4_ADMITTED_CONSOLE_REAL_RUNNER') == '1',
                     'SOURCE ONLY; exact existing nested-runner admission and isolation required')
class RealRunnerExecutionFlowTests(_ExecutionFixture):
    """Future actual runner/Git/Store/export cases; no mocked success marker."""

    def corrupt_finished_run(self, missing):
        self.authorize()
        def changed(invocation):
            self.calls.append(copy.deepcopy(invocation))
            result = execute_fixture_operation(invocation)
            if invocation['request']['step'] == 'run':
                state = self.state()
                marker = next(iter(state['workspaces'].values()))['run']
                self.assertEqual(marker['operation_id'], invocation['request']['operation_id'])
                if missing: del marker['operation_id']
                else: marker['operation_id'] = 'foreign-run-operation'
                atomic_json(self.state_path, state)
            return result
        self.configure(invoke=changed)
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual([row['request']['step'] for row in self.calls], ['claim', 'prepare', 'run'])
        self.assertFalse(self.state()['deliveries'])
        self.assert_unknown_survives_reopen()

    def test_real_run_with_wrong_operation_marker_cannot_submit_or_export(self):
        self.corrupt_finished_run(missing=False)

    def test_real_run_with_missing_operation_marker_cannot_submit_or_export(self):
        self.corrupt_finished_run(missing=True)

    def test_real_registered_authorized_task_executes_once_and_exports_existing_contract(self):
        self.authorize(); original_flow = self.controller.original_provenance()['inputs']
        self.configure(invoke=self.invoke_real_runner)
        result = self.execute(); self.assert_not_accepted(result)
        self.assertEqual(result['stage'], 'exported')
        self.assertEqual(result['delivery'], dict(submitted=True, exported=True, sha256=EXPECTED_SHA))
        self.assertFalse(result['reconciliation_required']); self.assertFalse(result['can_execute'])
        state = self.state(); delivery = state['deliveries'][self.wp_id]
        self.assertEqual(base64.b64decode(delivery['content_base64']), EXPECTED)
        assignment = next(a for a in state['snapshot']['assignments'] if a['id'] == delivery['assignment_id'])
        self.assertEqual(assignment['worker_ref'], self.worker_id); self.assertEqual(assignment['session_ref'], self.session_id)
        self.assertEqual(assignment['state'], 'released')
        workspace = state['workspaces'][assignment['workspace_id']]
        self.assertEqual(workspace['run']['state'], 'finished'); self.assertEqual(workspace['run']['exit_code'], 0)
        self.assertEqual((self.root / workspace['path'] / OUTPUT).read_bytes(), EXPECTED)
        before = self.state_path.read_bytes(); captured = extract_document_delivery(self.root, self.export_request())
        self.assertEqual(captured['delivery_bytes'], EXPECTED)
        self.assertEqual(captured['binding']['provenance'], 'synthetic_fixture')
        self.assertEqual(captured['binding']['submit_operation_id'], self.original_operation('submit')['operation_id'])
        self.assertEqual(before, self.state_path.read_bytes())
        quality = self.controller.handle('quality-status', dict(handle=self.handle))
        self.assertEqual(quality['stages']['export']['state'], 'recorded')
        self.assertFalse(quality['stages']['export']['verified'])
        self.assertEqual(quality['submit_operation_id'], self.original_operation('submit')['operation_id'])
        for name, stage in quality['stages'].items():
            if name != 'export': self.assertEqual(stage['state'], 'missing')
            self.assertFalse(stage['verified'])
        self.assertEqual(quality['engineering_acceptance'], 'not_verified')
        self.assertEqual(before, self.state_path.read_bytes())
        self.assertEqual(self.controller.original_provenance()['inputs'], original_flow)
        requests = [row['request'] for row in self.calls]
        self.assertEqual(len({r['operation_id'] for r in requests}), len(requests))
        self.assertEqual(len([r for r in requests if r['step'] == 'run']), 1)

    def test_completed_journey_reopen_does_not_rerun_or_resubmit(self):
        self.authorize(); self.configure(invoke=self.invoke_real_runner); self.execute()
        original = self.controller.original_provenance(); before = self.state_path.read_bytes(); count = len(self.calls)
        self.reopen()
        self.assertEqual(self.controller.original_provenance(), original)
        self.assertEqual(self.status()['stage'], 'exported')
        self.configure(invoke=self.invoke_real_runner)
        # An implementation may return the verified historical status or refuse
        # a repeated execute; it MUST NOT repeat any native/Store invocation.
        try: result = self.execute()
        except ValueError: result = self.status()
        self.assertEqual(result['stage'], 'exported'); self.assert_not_accepted(result)
        self.assertEqual(len(self.calls), count); self.assertEqual(before, self.state_path.read_bytes())
        self.assertEqual(len(self.state()['deliveries']), 1)

    def test_lost_submit_response_preserves_real_delivery_and_blocks_automatic_release(self):
        self.authorize()
        def lost(invocation):
            self.calls.append(copy.deepcopy(invocation))
            result = execute_fixture_operation(invocation)
            if invocation['request']['step'] == 'submit':
                raise OSError('synthetic lost response AFTER real submit, with real runner preceding it')
            return result
        self.configure(invoke=lost)
        with self.assertRaises(OSError): self.execute()
        state = self.state(); self.assertEqual(len(state['deliveries']), 1)
        self.assertEqual(state['operations'][self.original_operation('submit')['operation_id']]['result']['accepted'], False)
        self.assertNotIn('release', [row['request']['step'] for row in self.calls])
        self.assert_unknown_survives_reopen()

    def test_changed_artifact_after_completed_delivery_is_not_exported_as_original(self):
        self.authorize(); self.configure(invoke=self.invoke_real_runner); self.execute()
        state = self.state(); workspace = next(iter(state['workspaces'].values()))
        path = self.root / workspace['path'] / OUTPUT; path.write_bytes(b'changed after original delivery\n')
        before = self.state_path.read_bytes(); count = len(self.calls)
        with self.assertRaises(ValueError): extract_document_delivery(self.root, self.export_request())
        self.assertEqual(before, self.state_path.read_bytes()); self.assertEqual(len(self.calls), count)


if __name__ == '__main__':
    unittest.main()
