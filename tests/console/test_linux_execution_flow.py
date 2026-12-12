"""Prepared, NOT RUN: fixed Linux console execution integration.

The future harness must independently admit the complete controller/Store/Git
and fixed-worker domain, freeze this source and its original fixture imports,
then explicitly select this suite. The environment variable is only a suite
selector, never evidence of admission. No HTTP, provider, real model session,
installation, Gate acceptance or host service is exercised by these cases.

Success cases use the real Linux fixed worker. Lost-response/corruption cases
explicitly inject faults around those real effects; they do not fake a successful
runner or manufacture authority. Until that exact run occurs all are NOT_RUN.
"""
import base64
import copy
import os
import sys
import unittest
from unittest.mock import patch

from test_execution_flow import (
    _ExecutionFixture, DEFAULT_INVOKE, CONTENT, OUTPUT, EXPECTED, EXPECTED_SHA,
)
from framework.lite.console_execution import (
    execute_fixture_operation, execute_linux_fixture_operation,
)
from framework.lite.delivery import extract_document_delivery
from framework.local.storage import atomic_json, fingerprint


@unittest.skipUnless(
    sys.platform == 'linux' and os.environ.get('V4_TEST_LINUX_CONSOLE_FIXTURE') == '1',
    'NOT_RUN until the exact whole Linux fixture domain is independently admitted',
)
class LinuxExecutionFlowTests(_ExecutionFixture):
    def invoke_linux(self, invocation):
        self.calls.append(copy.deepcopy(invocation))
        return execute_linux_fixture_operation(invocation)

    def configure(self, controller=None, invoke=DEFAULT_INVOKE, **changes):
        return super().configure(
            controller=controller,
            invoke=self.invoke_linux if invoke is DEFAULT_INVOKE else invoke,
            **changes,
        )

    def test_default_and_configuration_have_no_execution_effect(self):
        before = self.state_path.read_bytes()
        self.assertFalse(self.status()['can_execute'])
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual(before, self.state_path.read_bytes())
        self.authorize()
        original = self.controller.original_provenance()['inputs']
        before = self.state_path.read_bytes()
        self.configure()
        self.assertEqual(self.calls, [])
        self.assertEqual(before, self.state_path.read_bytes())
        self.assertEqual(self.controller.original_provenance()['inputs'], original)
        self.assert_not_accepted(self.status())
        self.reopen()
        self.assertFalse(self.status()['invocation_available'])
        self.assertFalse(self.status()['can_execute'])
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual(self.calls, [])

    def test_real_linux_journey_preserves_original_requests_and_exports_without_acceptance(self):
        self.authorize()
        original = self.controller.original_provenance()['inputs']
        identities = copy.deepcopy({key: self.state()['snapshot'][key]
                                    for key in ('workers', 'sessions', 'authorizations')})
        self.configure()
        result = self.execute()
        self.assert_not_accepted(result)
        self.assertEqual(result['stage'], 'exported')
        self.assertEqual(result['delivery'], dict(submitted=True, exported=True, sha256=EXPECTED_SHA))
        self.assertFalse(result['can_execute'])
        self.assertFalse(result['reconciliation_required'])
        self.assertEqual([row['request']['step'] for row in self.calls],
                         ['claim', 'prepare', 'run', 'submit', 'release', 'export'])
        state = self.state()
        # No new sessions, grants, providers or implicit approvals are created.
        for key, value in identities.items(): self.assertEqual(state['snapshot'][key], value)
        self.assertEqual(self.controller.original_provenance()['inputs'], original)
        workspace = next(iter(state['workspaces'].values()))
        marker = workspace['run']
        self.assertEqual(marker['backend'], 'linux-fixed-synthetic-demo')
        self.assertEqual(marker['state'], 'finished')
        self.assertEqual(marker['exit_code'], 0)
        self.assertGreater(marker['pid'], 0)
        self.assertEqual(marker['operation_id'], self.original_operation('run')['operation_id'])
        self.assertEqual(marker['content_sha256'], EXPECTED_SHA)
        self.assertEqual(marker['path'], OUTPUT)
        self.assertEqual((self.root / workspace['path'] / OUTPUT).read_bytes(), EXPECTED)
        delivered = state['deliveries'][self.wp_id]
        self.assertEqual(base64.b64decode(delivered['content_base64']), EXPECTED)
        operations = self.controller.original_provenance()['execution']['operations']
        for row in operations:
            self.assertTrue(row['attempted']); self.assertTrue(row['observed'])
            request = row['request']
            if request['step'] == 'export': continue
            receipt = state['operations'][request['operation_id']]
            self.assertEqual(receipt['revision'], request['expected_revision'] + 1)
            self.assertEqual(receipt['intent'], fingerprint(dict(action=request['action'],
                payload=request['payload'], actor=request['actor'])))
            self.assertEqual(row['receipt_sha256'], fingerprint(receipt))
        before = self.state_path.read_bytes()
        captured = extract_document_delivery(self.root, self.export_request())
        self.assertEqual(captured['delivery_bytes'], EXPECTED)
        self.assertEqual(captured['binding']['submit_operation_id'],
                         self.original_operation('submit')['operation_id'])
        quality = self.controller.handle('quality-status', dict(handle=self.handle))
        self.assertEqual(quality['stages']['export']['state'], 'recorded')
        self.assertFalse(quality['stages']['export']['verified'])
        self.assertEqual(quality['engineering_acceptance'], 'not_verified')
        for key, value in quality['stages'].items():
            if key != 'export': self.assertEqual(value['state'], 'missing')
            self.assertFalse(value['verified'])
        self.assertEqual(before, self.state_path.read_bytes())

    def test_clean_reopen_observes_completed_delivery_without_reexecution(self):
        self.authorize(); self.configure(); self.execute()
        original = self.controller.original_provenance()
        before = self.state_path.read_bytes(); count = len(self.calls)
        self.reopen()
        self.assertEqual(self.controller.original_provenance(), original)
        self.assertEqual(self.status()['stage'], 'exported')
        self.assertFalse(self.status()['invocation_available'])
        self.configure()
        self.assertEqual(self.execute()['stage'], 'exported')
        self.assertEqual(len(self.calls), count)
        self.assertEqual(before, self.state_path.read_bytes())
        self.assertEqual(len(self.state()['deliveries']), 1)

    def test_actual_run_lost_response_cannot_be_retried_after_reopen(self):
        self.authorize()
        def lost(invocation):
            result = self.invoke_linux(invocation)
            if invocation['request']['step'] == 'run':
                raise OSError('injected response loss AFTER the real fixed worker completed')
            return result
        self.configure(invoke=lost)
        with self.assertRaises(OSError): self.execute()
        workspace = next(iter(self.state()['workspaces'].values()))
        self.assertEqual(workspace['state'], 'finished')
        self.assertEqual((self.root / workspace['path'] / OUTPUT).read_bytes(), EXPECTED)
        rows = self.controller.original_provenance()['execution']['operations']
        self.assertEqual(rows[-1]['request']['step'], 'run')
        self.assertTrue(rows[-1]['attempted']); self.assertFalse(rows[-1]['observed'])
        self.assertFalse(self.state()['deliveries'])
        self.assert_unknown_survives_reopen()

    def test_actual_submit_lost_response_retains_delivery_without_automatic_release(self):
        self.authorize()
        def lost(invocation):
            result = self.invoke_linux(invocation)
            if invocation['request']['step'] == 'submit':
                raise OSError('injected response loss AFTER the real original submit')
            return result
        self.configure(invoke=lost)
        with self.assertRaises(OSError): self.execute()
        self.assertEqual(len(self.state()['deliveries']), 1)
        receipt = self.state()['operations'][self.original_operation('submit')['operation_id']]
        self.assertFalse(receipt['result']['accepted'])
        self.assertNotIn('release', [row['request']['step'] for row in self.calls])
        self.assert_unknown_survives_reopen()

    def test_linux_dispatch_failure_never_falls_back_to_darwin(self):
        self.authorize(); self.configure()
        with patch('framework.local.linux_fixture_runner.run', side_effect=OSError('injected Linux refusal')) as linux:
            with patch('framework.local.runner.run') as darwin:
                with self.assertRaisesRegex(OSError, 'Linux refusal'): self.execute()
        self.assertEqual(linux.call_count, 1); darwin.assert_not_called()
        self.assertEqual(next(iter(self.state()['workspaces'].values()))['state'], 'prepared')
        self.assert_unknown_survives_reopen()

    def test_original_dispatcher_keeps_its_darwin_route_on_linux(self):
        self.authorize()
        def original(invocation):
            self.calls.append(copy.deepcopy(invocation))
            return execute_fixture_operation(invocation)
        self.configure(invoke=original)
        with patch('framework.local.runner.run', side_effect=ValueError('original Darwin gate')) as darwin:
            with patch('framework.local.linux_fixture_runner.run') as linux:
                with self.assertRaisesRegex(ValueError, 'Darwin gate'): self.execute()
        self.assertEqual(darwin.call_count, 1); linux.assert_not_called()
        self.assert_unknown_survives_reopen()

    def test_changed_content_fingerprint_is_rejected_before_fixed_run(self):
        self.authorize()
        def changed(invocation):
            self.calls.append(copy.deepcopy(invocation))
            altered = copy.deepcopy(invocation)
            if altered['request']['step'] == 'run': altered['content'] = CONTENT + 'changed'
            return execute_linux_fixture_operation(altered)
        self.configure(invoke=changed)
        with patch('framework.local.linux_fixture_runner.run') as linux:
            with self.assertRaisesRegex(ValueError, 'content differs'): self.execute()
        linux.assert_not_called()
        self.assertIsNone(next(iter(self.state()['workspaces'].values()))['run'])
        self.assert_unknown_survives_reopen()

    def test_browser_cannot_select_backend_or_supply_command_or_identity(self):
        self.authorize(); self.configure(); before = self.state_path.read_bytes()
        for key, value in [('backend', 'linux-fixed-synthetic-demo'), ('command', ['/bin/sh']),
                           ('actor', self.actor), ('path', OUTPUT), ('content', CONTENT),
                           ('invoke', True), ('admitted', True)]:
            with self.subTest(key=key), self.assertRaises(ValueError): self.execute(**{key: value})
        with self.assertRaises(ValueError):
            execute_linux_fixture_operation(dict(format='console-fixture-invocation/1',
                root=str(self.root), request={}, content=None, backend='linux'))
        self.assertEqual(self.calls, [])
        self.assertEqual(before, self.state_path.read_bytes())

    def test_real_run_with_changed_backend_cannot_submit(self):
        self.authorize()
        def changed(invocation):
            result = self.invoke_linux(invocation)
            if invocation['request']['step'] == 'run':
                state = self.state()
                next(iter(state['workspaces'].values()))['run']['backend'] = 'external'
                atomic_json(self.state_path, state)
            return result
        self.configure(invoke=changed)
        with self.assertRaises(ValueError): self.execute()
        self.assertFalse(self.state()['deliveries'])
        self.assert_unknown_survives_reopen()

    def test_real_run_with_changed_operation_id_cannot_submit(self):
        self.authorize()
        def changed(invocation):
            result = self.invoke_linux(invocation)
            if invocation['request']['step'] == 'run':
                state = self.state()
                next(iter(state['workspaces'].values()))['run']['operation_id'] = 'unrelated-run'
                atomic_json(self.state_path, state)
            return result
        self.configure(invoke=changed)
        with self.assertRaises(ValueError): self.execute()
        self.assertFalse(self.state()['deliveries'])
        self.assert_unknown_survives_reopen()

    def test_export_rejects_other_backend_markers_after_real_completed_delivery(self):
        self.authorize(); self.configure(); self.execute()
        original = self.state(); request = self.export_request(); count = len(self.calls)
        self.assertEqual(extract_document_delivery(self.root, request)['delivery_bytes'], EXPECTED)
        for backend in ('external', 'linux', 'linux-fixed-synthetic-demo-unreviewed'):
            state = copy.deepcopy(original)
            next(iter(state['workspaces'].values()))['run']['backend'] = backend
            atomic_json(self.state_path, state)
            before = self.state_path.read_bytes()
            with self.subTest(backend=backend), self.assertRaisesRegex(ValueError, 'synthetic assignment'):
                extract_document_delivery(self.root, request)
            self.assertEqual(before, self.state_path.read_bytes())
            self.assertEqual(len(self.calls), count)

    def test_owner_pause_after_real_run_blocks_submit_and_does_not_clear_unknown(self):
        self.authorize()
        def paused(invocation):
            result = self.invoke_linux(invocation)
            if invocation['request']['step'] == 'run':
                state = self.state(); state['snapshot']['project']['paused'] = True
                atomic_json(self.state_path, state)
            return result
        self.configure(invoke=paused)
        with self.assertRaises(ValueError): self.execute()
        self.assertFalse(self.state()['deliveries'])
        self.assertTrue(self.status()['reconciliation_required'])
        original = self.controller.original_provenance()
        self.reopen()
        self.assertEqual(self.controller.original_provenance(), original)
        self.assertFalse(self.status()['can_execute'])
        with self.assertRaises(ValueError): self.execute()
        self.assertEqual([row['request']['step'] for row in self.calls], ['claim', 'prepare', 'run'])


if __name__ == '__main__':
    unittest.main()
