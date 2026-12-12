"""Prepared source tests; fake boundary/server are not actual admission.

No socket, real installation, browser, Worker or provider is activated here.
Select only in an independently reviewed isolated harness.
"""
from contextlib import contextmanager
import os
import unittest
from unittest.mock import patch

from framework.lite import native_console as subject


@unittest.skipUnless(os.environ.get('V4_NATIVE_CONSOLE_COMPOSITION') == '1',
                     'Prepared; environment flag selects tests, not admission')
class NativeConsoleCompositionTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.forwarded = []
        self.server_inputs = []
        events = self.events
        forwarded = self.forwarded

        class Boundary:
            def __enter__(self):
                events.append('boundary.enter')
            def __exit__(self, *exc):
                events.append('boundary.exit')
                return True  # Must not suppress body exceptions.

        class App:
            def __enter__(self):
                events.append('app.enter')
                return self
            def __exit__(self, *exc):
                events.append('app.close')
            def handle(self, action, payload):
                forwarded.append((action, payload))
                if action != 'describe':
                    raise AssertionError('no automatic mutations')
                return {'profile': 'ubuntu-expense-summary/1', 'execution_admitted': False}
            def original_provenance(self):
                return {'original': 'retained'}
            def provide_authorization(self, **value):
                forwarded.append(('original-authorization', value))
                return {'preserved': True, 'granted': False}

        class Server:
            def handle_request(self):
                events.append('server.poll')

        self.app = App()
        self.server = Server()
        self.args = dict(original_setup_bytes=b'original pinned setup', expected_sha256='a' * 64,
                         asset_root='/fixed/assets', serving_boundary=Boundary())

        @contextmanager
        def server(**kwargs):
            self.server_inputs.append(kwargs)
            events.append('server.enter')
            try:
                yield self.server
            finally:
                events.append('server.close')

        self.open_app = patch.object(subject, 'open_native_app', return_value=self.app).start()
        self.addCleanup(patch.stopall)
        self.assets = patch.object(subject, 'console_resources', return_value={'/': b'fixed assets'}).start()
        self.open_server = patch.object(subject, 'open_console_server', side_effect=server).start()
        patch.object(subject.secrets, 'token_hex', return_value='b' * 64).start()

    def test_original_installation_inputs_default_execution_disabled(self):
        with subject.open_native_console(**self.args) as session:
            self.assertEqual(session.describe()['execution_admitted'], False)
            self.assertEqual(session.original_provenance(), {'original': 'retained'})
        self.open_app.assert_called_once_with(original_setup_bytes=self.args['original_setup_bytes'],
            expected_sha256=self.args['expected_sha256'], launcher=None, worker=None)
        self.assertIs(self.server_inputs[0]['controller'], self.app)
        self.assertEqual(self.forwarded, [('describe', {})])

    def test_lifetime_closes_listener_before_original_app_and_boundary(self):
        with subject.open_native_console(**self.args) as session:
            self.assertTrue(session.serve_once(timeout_seconds=.01))
        self.assertEqual(self.events, ['boundary.enter', 'app.enter', 'server.enter',
                                      'server.poll', 'server.close', 'app.close', 'boundary.exit'])
        with self.assertRaises(ValueError):
            session.describe()

    def test_capability_returned_only_once_and_never_in_assets(self):
        with subject.open_native_console(**self.args) as session:
            self.assertEqual(session.take_url(), 'http://127.0.0.1:18743/#v4-cap=' + 'b' * 64)
            with self.assertRaises(ValueError):
                session.take_url()
        self.assertEqual(self.server_inputs[0]['resources'], {'/': b'fixed assets'})

    def test_stop_only_stops_accepts(self):
        with subject.open_native_console(**self.args) as session:
            session.request_stop()
            self.assertFalse(session.serve_once())
        self.assertEqual(self.forwarded, [])
        self.assertNotIn('server.poll', self.events)

    def test_original_authorization_forwarded_without_manufacture(self):
        original = {'operation_id': 'original', 'expected_revision': 2, 'payload': {'bounded': True}}
        with subject.open_native_console(**self.args) as session:
            value = session.provide_authorization(handle='c' * 32, original_request=original)
            self.assertFalse(value['granted'])
        self.assertEqual(self.forwarded, [('original-authorization',
            {'handle': 'c' * 32, 'original_request': original})])

    def test_no_fixture_execution_or_installation_api_exposed(self):
        with subject.open_native_console(**self.args) as session:
            for name in ('enable_fixture_execution', 'capture_delivery', 'provide_quality_observation',
                         'initialize', 'apply_native_install', 'handle', 'server'):
                self.assertFalse(hasattr(session, name))

    def test_missing_boundary_refused_before_assets_or_installation(self):
        self.args['serving_boundary'] = None
        with self.assertRaises(ValueError), subject.open_native_console(**self.args):
            pass
        self.assets.assert_not_called()
        self.open_app.assert_not_called()
        self.open_server.assert_not_called()

    def test_invalid_port_or_partial_launcher_refused_without_effects(self):
        for invalid in (True, 0, 80, 65536, '18743'):
            with self.subTest(port=invalid), self.assertRaises(ValueError), subject.open_native_console(**dict(self.args, port=invalid)):
                pass
        with self.assertRaises(ValueError), subject.open_native_console(**dict(self.args, launcher=object())):
            pass
        self.open_app.assert_not_called()

    def test_original_launcher_worker_forwarded_together(self):
        launcher = object()
        worker = {'worker_id': 'original', 'session_id': 'original', 'actor': 'original'}
        with subject.open_native_console(**dict(self.args, launcher=launcher, worker=worker)):
            pass
        self.assertIs(self.open_app.call_args.kwargs['launcher'], launcher)
        self.assertEqual(self.open_app.call_args.kwargs['worker'], worker)

    def test_install_restore_failure_does_not_bind_or_retry(self):
        self.open_app.side_effect = ValueError('original installation incomplete')
        with self.assertRaises(ValueError), subject.open_native_console(**self.args):
            pass
        self.open_app.assert_called_once()
        self.open_server.assert_not_called()
        self.assertEqual(self.events, ['boundary.enter', 'boundary.exit'])

    def test_listener_failure_closes_original_app_without_retry(self):
        self.open_server.side_effect = OSError('address unavailable')
        with self.assertRaises(OSError), subject.open_native_console(**self.args):
            pass
        self.open_server.assert_called_once()
        self.assertEqual(self.events, ['boundary.enter', 'app.enter', 'app.close', 'boundary.exit'])

    def test_body_error_is_not_suppressed_by_boundary(self):
        with self.assertRaisesRegex(RuntimeError, 'original failure'):
            with subject.open_native_console(**self.args):
                raise RuntimeError('original failure')
        self.assertEqual(self.events[-3:], ['server.close', 'app.close', 'boundary.exit'])

    def test_finite_poll_limit_and_invalid_budget(self):
        with subject.open_native_console(**self.args) as session:
            value = session.serve(max_requests=2, deadline_seconds=1)
            self.assertEqual(value['polls'], 2)
            for count in (0, True, 4097):
                with self.assertRaises(ValueError):
                    session.serve(max_requests=count)

    def test_trusted_capture_and_completion_facade_preserve_dependencies(self):
        from unittest.mock import Mock
        bridge,reader,recovery=object(),object(),object()
        self.app.configure_capture=Mock(return_value={'configured':True})
        self.app.capture_inputs=Mock(return_value={'provisional':True})
        self.app.configure_completion=Mock(return_value={'execution_admitted':False})
        args=dict(reader=reader,recovery=recovery,expected_result_sha256='d'*64,
            recovery_review_sha256='e'*64,worker_id='original-worker',session_id='original-session',actor='original-actor',lease_seconds=600)
        with subject.open_native_console(**self.args) as session:
            self.assertEqual(session.configure_capture(bridge=bridge),{'configured':True})
            self.assertEqual(session.capture_inputs(handle='c'*32,confirm=True),{'provisional':True})
            self.assertEqual(session.configure_completion(**args),{'execution_admitted':False})
        self.app.configure_capture.assert_called_once_with(bridge=bridge)
        self.app.capture_inputs.assert_called_once_with(handle='c'*32,confirm=True)
        self.app.configure_completion.assert_called_once_with(**args)
        self.assertEqual(self.forwarded,[])  # Never exposed via public HTTP handle.

    def test_trusted_facade_refuses_closed_or_inherited_lifetime(self):
        from unittest.mock import Mock
        import framework.lite.console_fixture_launcher as lifetime
        self.app.configure_capture=Mock();self.app.capture_inputs=Mock();self.app.configure_completion=Mock()
        with subject.open_native_console(**self.args) as session:
            actions=(lambda:session.configure_capture(bridge=object()),
                lambda:session.capture_inputs(handle='c'*32,confirm=True),
                lambda:session.configure_completion(reader=object(),recovery=object(),expected_result_sha256='d'*64,
                    recovery_review_sha256='e'*64,worker_id='worker',session_id='session',actor='actor'))
            with patch.object(lifetime.os,'getpid',return_value=-1):
                for action in actions:
                    with self.assertRaises(ValueError):action()
        for action in actions:
            with self.assertRaises(ValueError):action()
        self.app.configure_capture.assert_not_called();self.app.capture_inputs.assert_not_called()
        self.app.configure_completion.assert_not_called()


if __name__ == '__main__':
    unittest.main()
