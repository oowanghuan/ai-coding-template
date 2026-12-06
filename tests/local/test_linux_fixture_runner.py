"""Prepared Linux fixed-worker cases; run only in the reviewed isolated domain.

Real-process cases use the pinned helper and real Store/Git receipts. Fault cases
are explicitly injected observations, not proof that native writers were stopped.
No test authorizes execution by its existence. This source increment is NOT_RUN.
"""
import copy
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from framework.local import linux_fixture_runner as runner
from framework.local.runner import run as darwin_run
import test_local as fixture_helpers

ACTOR = fixture_helpers.ACTOR
OWNER = fixture_helpers.OWNER


@unittest.skipUnless(
    sys.platform == 'linux' and os.environ.get('V4_TEST_LINUX_CONSOLE_FIXTURE') == '1',
    'requires reviewed Linux fixture domain; environment flag selects tests only',
)
class LinuxFixtureRunnerTests(unittest.TestCase):
    setUp = fixture_helpers.LocalTests.setUp
    init = fixture_helpers.LocalTests.init
    state = fixture_helpers.LocalTests.state
    change = fixture_helpers.LocalTests.change
    claim = fixture_helpers.LocalTests.claim
    start = fixture_helpers.LocalTests.start

    def ready(self):
        self.init()
        credentials = self.claim()
        self.start(credentials)
        return credentials

    def invoke(self, credentials, **kw):
        args = dict(path='src/out.txt', content='fixed synthetic\n', operation_id='linux-run',
                    expected_revision=self.state()['revision'])
        args.update(kw)
        return runner.run(self.root, credentials, ACTOR, **args)

    def workspace(self, credentials):
        return self.state()['workspaces'][credentials['workspace_id']]

    def test_real_fixed_child_receipt_and_replay_without_second_spawn(self):
        credentials = self.ready()
        before = self.state()['revision']
        result = self.invoke(credentials)
        self.assertEqual(result['backend'], runner.BACKEND)
        self.assertEqual(result['operation_id'], 'linux-run')
        self.assertEqual(result['unknown_operations'], [])
        self.assertEqual(result['exit_code'], 0)
        self.assertEqual(result['pid'], result['process_group'])
        with self.assertRaises(ProcessLookupError):
            os.killpg(result['process_group'], 0)
        state = self.state()
        receipt = state['operations']['linux-run']
        self.assertEqual(receipt['action'], 'run-begin')
        self.assertEqual(receipt['actor'], ACTOR)
        self.assertEqual(receipt['result'], {'workspace_id': credentials['workspace_id']})
        self.assertGreater(state['revision'], before)
        self.assertFalse(state['deliveries'])
        self.assertFalse((self.root / 'src/out.txt').exists())
        with patch.object(runner.subprocess, 'Popen', side_effect=AssertionError('must not spawn')):
            self.assertEqual(self.invoke(credentials, expected_revision=0), result)
        self.assertEqual(self.state(), state)
        with self.assertRaisesRegex(ValueError, 'different intent'):
            self.invoke(credentials, content='changed', expected_revision=0)

    def test_real_fixed_argv_clean_environment_and_large_stdin(self):
        credentials = self.ready()
        original = subprocess.Popen
        captured = []

        def observe(*args, **kwargs):
            captured.append((copy.deepcopy(args), dict(kwargs)))
            return original(*args, **kwargs)

        with patch.dict(os.environ, {'V4_POISON_CREDENTIAL': 'never-in-child'}), \
                patch.object(runner.subprocess, 'Popen', side_effect=observe):
            result = self.invoke(credentials, content='\u6587' * 21000)
        # verify_workspace runs Git through subprocess.run/Popen too.
        calls = [entry for entry in captured if entry[0][0][0] == '/usr/bin/python3']
        self.assertEqual(len(calls), 1)
        argv, kwargs = calls[0][0][0], calls[0][1]
        self.assertEqual(argv[:4], ['/usr/bin/python3', '-I', '-B', '-S'])
        self.assertEqual(Path(argv[4]).name, 'worker_process.py')
        self.assertEqual(hashlib.sha256(Path(argv[4]).read_bytes()).hexdigest(), runner.WORKER_SHA256)
        self.assertTrue(kwargs['start_new_session'])
        self.assertTrue(kwargs['close_fds'])
        self.assertNotIn('V4_POISON_CREDENTIAL', kwargs['env'])
        self.assertEqual(set(kwargs['env']), {'HOME', 'TMPDIR', 'PATH', 'PYTHONNOUSERSITE',
                                            'PYTHONDONTWRITEBYTECODE', 'LANG'})
        self.assertEqual(result['exit_code'], 0)

    def test_original_darwin_gate_still_refuses_before_store_write(self):
        credentials = self.ready()
        before = self.state()
        with self.assertRaisesRegex(ValueError, 'sandbox unavailable'):
            darwin_run(self.root, credentials, ACTOR, 'src/out.txt', 'x', 'old-run', before['revision'])
        self.assertEqual(self.state(), before)

    def test_non_linux_and_worker_drift_refuse_before_run_intent(self):
        credentials = self.ready()
        before = self.state()
        with patch.object(runner.sys, 'platform', 'darwin'):
            with self.assertRaisesRegex(ValueError, 'Linux fixed fixture unavailable'):
                self.invoke(credentials)
        with patch.object(runner, 'WORKER_SHA256', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'source binding mismatch'):
                self.invoke(credentials)
        self.assertEqual(self.state(), before)

    def test_direct_local_namespace_refused_without_original_receipt_change(self):
        self.init()
        credentials = self.change('claim', dict(wp_id='WP-DEMO', worker_id='worker-a',
            session_id='session-a', lease_seconds=300, execution_domain='direct-local-only'))['operation']['result']
        self.start(credentials)
        before = self.state()
        with self.assertRaisesRegex(ValueError, 'direct-local namespace'):
            self.invoke(credentials)
        self.assertEqual(self.state(), before)

    def test_bounds_nan_bool_and_content_are_rejected_without_write(self):
        credentials = self.ready()
        before = self.state()
        for values in ({'timeout': float('nan')}, {'timeout': True}, {'timeout': 61},
                       {'delay_seconds': float('inf')}, {'delay_seconds': -1},
                       {'content': 'x' * 65537}):
            with self.subTest(values=list(values)):
                with self.assertRaisesRegex(ValueError, 'bounded synthetic'):
                    self.invoke(credentials, **values)
        self.assertEqual(self.state(), before)

    def test_stale_revision_is_not_replanned(self):
        credentials = self.ready()
        before = self.state()
        with self.assertRaises(ValueError):
            self.invoke(credentials, expected_revision=0)
        self.assertEqual(self.state(), before)

    def test_real_timeout_waits_owned_child_and_refuses_replay(self):
        credentials = self.ready()
        with self.assertRaisesRegex(ValueError, 'timeout'):
            self.invoke(credentials, delay_seconds=2, timeout=0.1)
        workspace = self.workspace(credentials)
        self.assertEqual(workspace['state'], 'stopped')
        self.assertEqual(workspace['run']['operation_id'], 'linux-run')
        with self.assertRaises(ProcessLookupError):
            os.killpg(workspace['run']['process_group'], 0)
        before = self.state()
        with patch.object(runner.subprocess, 'Popen', side_effect=AssertionError('no replay')):
            with self.assertRaisesRegex(ValueError, 'do not repeat'):
                self.invoke(credentials, delay_seconds=2, timeout=0.1, expected_revision=0)
        self.assertEqual(self.state(), before)

    def test_real_process_started_fault_stops_before_unobserved_run(self):
        credentials = self.ready()

        def fault(stage):
            if stage == 'process_started':
                raise RuntimeError('injected after spawn')

        with self.assertRaisesRegex(RuntimeError, 'injected'):
            self.invoke(credentials, fault=fault)
        workspace = self.workspace(credentials)
        self.assertEqual(workspace['state'], 'stopped')
        with self.assertRaises(ProcessLookupError):
            os.killpg(workspace['run']['process_group'], 0)
        self.assertFalse(self.state()['deliveries'])

    def test_real_revocation_preserves_original_operation_and_stops(self):
        credentials = self.ready()

        def revoke(stage):
            if stage == 'process_started':
                self.change('revoke', {'assignment_id': credentials['assignment_id'],
                            'reason': 'synthetic revoke'}, actor=OWNER, op='fixture-revoke')

        with self.assertRaises(ValueError):
            self.invoke(credentials, fault=revoke)
        self.assertEqual(self.workspace(credentials)['state'], 'stopped')
        self.assertIn('linux-run', self.state()['operations'])
        self.assertFalse(self.state()['deliveries'])

    def test_injected_popen_failure_retains_unknown_and_original_intent(self):
        credentials = self.ready()
        original = subprocess.Popen

        def fail_worker(argv, *args, **kwargs):
            if argv[0] == '/usr/bin/python3':
                raise OSError('injected ambiguous spawn')
            return original(argv, *args, **kwargs)

        with patch.object(runner.subprocess, 'Popen', side_effect=fail_worker):
            with self.assertRaises(OSError):
                self.invoke(credentials)
        workspace = self.workspace(credentials)
        self.assertEqual(workspace['state'], 'unknown')
        self.assertEqual(workspace['run']['unknown_operations'], ['linux-run'])
        before = self.state()
        with patch.object(runner.subprocess, 'Popen', side_effect=AssertionError('no replay')):
            with self.assertRaisesRegex(ValueError, 'do not repeat'):
                self.invoke(credentials, expected_revision=0)
        self.assertEqual(self.state(), before)
        with self.assertRaises(ValueError):
            self.change('release', credentials)

    def test_injected_group_uncertainty_never_publishes_finished(self):
        credentials = self.ready()
        # Child really completes; only the group observation is injected unknown.
        with patch.object(runner, '_group_absent', return_value=False), \
                patch.object(runner, '_stop', return_value=False):
            with self.assertRaisesRegex(ValueError, 'group remains'):
                self.invoke(credentials)
        workspace = self.workspace(credentials)
        self.assertEqual(workspace['state'], 'unknown')
        self.assertEqual(workspace['run']['unknown_operations'], ['linux-run'])
        self.assertFalse(self.state()['deliveries'])

    def test_injected_cleanup_error_returns_unknown_not_confirmed(self):
        child = Mock(pid=123456789, stdin=None)
        child.poll.side_effect = OSError('injected poll uncertainty')
        with patch.object(runner.os, 'killpg') as signal_group:
            self.assertFalse(runner._stop(child))
        signal_group.assert_not_called()
        self.assertFalse(runner._stop(None))

    def test_linked_output_is_preserved_and_not_executed(self):
        credentials = self.ready()
        workspace = self.workspace(credentials)
        directory = self.root / workspace['path']
        (directory / 'src/out.txt').symlink_to(directory / 'src/base.txt')
        before = (directory / 'src/base.txt').read_bytes()
        with self.assertRaises(ValueError):
            self.invoke(credentials)
        self.assertEqual((directory / 'src/base.txt').read_bytes(), before)
        self.assertEqual(self.workspace(credentials)['state'], 'unknown')
        self.assertEqual(self.workspace(credentials)['run']['unknown_operations'], ['linux-run'])


if __name__ == '__main__':
    unittest.main()
