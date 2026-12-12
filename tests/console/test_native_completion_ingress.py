"""Prepared NOT_RUN: real owned Store/capture and all trusted facades.

The reused fixture runs one fixed local Python child. Checker transport and
strong recovery observer are explicitly synthetic, service/kernel observations
are mocked, and no HTTP socket, native CLI, bwrap or provider is started.
"""
from datetime import datetime, timedelta, timezone
import copy
import os
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import test_native_completion as fixture
import test_bootstrap as bootstrap_fixture
from framework.lite import console_native, native_user_service
from framework.lite.console_native_app import NativeConsoleApp
from framework.lite.console_fixture_launcher import FixtureConsoleSession
from framework.lite.native_console import NativeConsoleSession
from framework.lite.native_task import PROFILE, PATHS


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires exact admitted isolated fixture')
class NativeCompletionIngressTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.NativeCompletionTests('test_actual_same_task_higher_fence_restore_and_single_submission')
        self.addCleanup(self.f.doCleanups);self.f.setUp()
        # Produce retained checker outputs with the existing explicit fake
        # transport, but DO NOT configure completion via its private fixture API.
        with patch.object(self.f,'bind',return_value=None):self.f.configure()
        self.observer=Mock(side_effect=self.f.observer)
        self.args=dict(reader=self.f.reader,observer=self.observer,
            expected_result_sha256=self.f.result_pin,recovery_review_sha256='a'*64,**self.f.worker)
        live_patch=patch.object(native_user_service.domain,'service_live')
        self.live=live_patch.start();self.addCleanup(live_patch.stop)
        self.facade()

    def facade(self):
        # Real facade chain; only listener/systemd lifetimes are synthetic.
        app=object.__new__(NativeConsoleApp);app._controller=self.f.controller
        self.app=app
        self.lifetime=FixtureConsoleSession(controller=app,server=SimpleNamespace(),
            origin='http://127.0.0.1:18743',capability='a'*64,fixture=None,invoke=None)
        session=NativeConsoleSession(self.lifetime)
        expiry=(datetime.now(timezone.utc)+timedelta(seconds=120)).strftime('%Y-%m-%dT%H:%M:%SZ')
        self.session=native_user_service.UserServiceSession(session,{'expires_at':expiry})

    def configure(self):return self.session.configure_completion_observer(**self.args)

    def test_real_facades_bind_original_executor_then_original_controlled_submit(self):
        executor=self.f.execution.executor;original=copy.deepcopy(self.f.execution.inputs['operations'])
        with patch.object(self.f.launcher,'bind',side_effect=AssertionError('no second executor')), \
             patch.object(executor,'start',side_effect=AssertionError('no relaunch')):
            view=self.configure()
            self.assertEqual(view['stage'],'completion_ready')
            self.assertTrue(view['reconciliation_required']);self.assertFalse(view['engineering_accepted'])
            self.assertIs(self.f.execution.completion.recovery.executor,executor)
            self.observer.assert_not_called()
            result=self.app.handle('collect-native',dict(handle=self.f.handle,confirm=True))
        self.assertEqual(result['stage'],'submitted');self.assertFalse(result['engineering_accepted'])
        self.assertEqual(self.f.execution.inputs['operations'],original)
        self.assertEqual(self.observer.call_count,2)  # Original before/after snapshot observations.

    def test_no_original_executor_cannot_bind_or_start_one(self):
        before=self.f.controller.original_provenance()
        with patch.object(self.f.execution,'executor',None), \
             patch.object(self.f.launcher,'bind',side_effect=AssertionError('no lazy bind')):
            with self.assertRaises(ValueError):self.configure()
        self.assertEqual(self.f.controller.original_provenance(),before)
        self.observer.assert_not_called()

    def test_fresh_execution_and_missing_capture_refuse_before_configuration(self):
        before=self.f.controller.original_provenance()
        for variant in (None,dict(self.f.execution.inputs,observation=None),
                        dict(self.f.execution.inputs,observation=dict(self.f.execution.inputs['observation'],result=None))):
            with self.subTest(variant=variant is None),patch.object(self.f.execution,'inputs',variant):
                with self.assertRaises(ValueError):self.configure()
        self.assertEqual(self.f.controller.original_provenance(),before)
        self.observer.assert_not_called()

    def test_blocked_owner_does_not_reset_through_facade(self):
        before=self.f.controller.original_provenance()
        self.f.execution._blocked=True
        with self.assertRaises(ValueError):self.configure()
        self.assertTrue(self.f.execution._blocked)
        self.assertIsNone(self.f.execution.completion)
        self.assertEqual(self.f.controller.original_provenance(),before)

    def test_expired_original_grant_refuses_without_provenance_change(self):
        before=self.f.controller.original_provenance()
        state=self.f.state()
        wp=next(x for x in state['snapshot']['work_packages'] if x['id']==self.f.execution.inputs['wp_id'])
        grant=next(x for x in state['snapshot']['authorizations'] if x['id']==wp['authorization_ref'])
        with patch.object(console_native,'now',return_value=grant['expires_at']):
            with self.assertRaises(ValueError):self.configure()
        self.assertEqual(self.f.controller.original_provenance(),before)
        self.observer.assert_not_called()

    def test_changed_captured_original_refuses_before_completion_journal(self):
        root=self.f.bridge.export_root/self.f.captured['relative_path']
        path=root/'inputs/subject/expense_summary.py'
        path.write_bytes(path.read_bytes()+b'# changed\n')
        before=self.f.controller.original_provenance()
        with self.assertRaises(ValueError):self.configure()
        self.assertIsNone(self.f.execution.completion)
        self.assertEqual(self.f.controller.original_provenance(),before)

    def test_read_clock_advancing_does_not_reject_unchanged_original_store(self):
        original=self.f.execution.store.inspect;calls=[]
        def inspect(*args,**kwargs):
            value=original(*args,**kwargs)
            calls.append(value['state']['revision'])
            value['observed_at']='2026-12-07T00:%02d:00Z' % len(calls)
            return value
        with patch.object(self.f.execution.store,'inspect',side_effect=inspect):
            self.assertEqual(self.configure()['stage'],'completion_ready')
        self.assertGreaterEqual(len(calls),2)
        self.assertEqual(len(set(calls)),1)
        self.observer.assert_not_called()

    def test_real_store_revision_change_during_capture_replay_still_refuses(self):
        original=self.f.bridge.replay;before=self.f.controller.original_provenance()
        def replay(**kwargs):
            result=original(**kwargs);state=self.f.state()
            self.f.store.change('worker-event',dict(worker_id=self.f.worker['worker_id'],event='heartbeat'),
                'fixture-owner',state['revision'],'ingress-concurrent-heartbeat')
            return result
        with patch.object(self.f.bridge,'replay',side_effect=replay),self.assertRaises(ValueError):
            self.configure()
        self.assertIn('ingress-concurrent-heartbeat',self.f.state()['operations'])
        self.assertIsNone(self.f.execution.completion)
        self.assertEqual(self.f.controller.original_provenance(),before)
        self.observer.assert_not_called()

    def test_closed_forked_or_expired_service_facade_never_reaches_controller(self):
        before=self.f.controller.original_provenance()
        for attribute,value in (('_closed',True),('_pid',-1)):
            with self.subTest(attribute=attribute),patch.object(self.session,attribute,value):
                with self.assertRaises(ValueError):self.configure()
        with patch.dict(self.session._service,expires_at='2000-01-01T00:00:00Z'):
            with self.assertRaises(ValueError):self.configure()
        self.lifetime._closed=True
        with self.assertRaises(ValueError):self.configure()
        self.assertEqual(self.f.controller.original_provenance(),before)
        self.observer.assert_not_called()

    def test_restore_uses_read_recovered_executor_once_and_keeps_original_launch(self):
        self.configure();original=self.f.controller.original_provenance();self.f.controller.close()
        self.f.controller=bootstrap_fixture.ConsoleBootstrapTests.bootstrap(self.f.fixture,
            task_profile=PROFILE,allowed_paths=list(PATHS))
        self.f.execution=self.f.controller._execution
        # Existing restore/status path, not the new observer ingress, rebinds
        # the original persisted executor. Never claim/start/new invocation.
        with patch.object(self.f.launcher,'bind',wraps=self.f.launcher.bind) as bind:
            self.f.controller.configure_native_execution(**self.f.worker,launcher=self.f.launcher)
            self.f.controller.configure_native_capture(bridge=self.f.bridge)
            self.f.controller.handle('native-status',{'handle':self.f.handle})
            self.assertEqual(bind.call_count,1)
            executor=self.f.execution.executor;self.facade()
            with patch.object(executor,'start',side_effect=AssertionError('no relaunch')):
                self.configure()
            self.assertEqual(bind.call_count,1)
        self.assertIs(self.f.execution.completion.recovery.executor,executor)
        self.assertEqual(self.f.controller.original_provenance(),original)

    def test_unreturned_completion_step_cannot_be_reconfigured_or_retried(self):
        self.configure();recovery=self.f.execution.completion.recovery;original=recovery.reconcile
        def lost(**kwargs):original(**kwargs);raise OSError('lost committed recovery response')
        with patch.object(recovery,'reconcile',side_effect=lost),self.assertRaises(OSError):
            self.app.handle('collect-native',dict(handle=self.f.handle,confirm=True))
        before=self.f.controller.original_provenance();state=self.f.store.path.read_bytes()
        self.assertFalse(self.f.execution.inputs['completion']['steps'][-1]['observed'])
        with self.assertRaises(ValueError):self.configure()
        self.assertEqual(self.f.controller.original_provenance(),before)
        self.assertEqual(self.f.store.path.read_bytes(),state)

    def test_new_trusted_method_is_not_an_http_action(self):
        from framework.lite.console_transport import ACTIONS
        self.assertNotIn('configure-completion-observer',ACTIONS)
        before=self.f.controller.original_provenance()
        with self.assertRaises(ValueError):
            self.app.handle('configure-completion-observer',dict(handle=self.f.handle,confirm=True))
        self.assertEqual(self.f.controller.original_provenance(),before)
        self.assertIsNone(self.f.execution.completion)
