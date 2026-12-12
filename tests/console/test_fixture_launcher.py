"""Prepared SOURCE ONLY; no candidate imports/tests/services have been run.

The first group replaces every boundary/bootstrap/server with explicit fakes:
it checks composition and cleanup, NEVER isolation or network admission. The
second group reuses real Git/Store/bootstrap fixtures with a fake serving boundary
and fake server; it is NOT HTTP, browser, runner or OS admission evidence.
Flags below only select future reviewed harness groups. They grant no permission
and cannot rehabilitate the failed M5 boundary. No provider or new PMO store.
"""
import copy
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_execution_flow as execution_fixture
from framework.lite import console_fixture_launcher as launcher

ROOT = Path(__file__).resolve().parents[2]
HANDLE = 'a' * 32
FIXTURE = dict(worker_id='fixed-worker', session_id='fixed-session', actor='fixed-author',
    path='docs/welcome.md', content='Fixed synthetic welcome.\n', lease_seconds=180, timeout=20)


class FakeBoundary:
    """An ordering fixture, explicitly NOT an admitted execution environment."""
    def __init__(self, events, fail=False, suppress=False):
        self.events=events; self.fail=fail; self.suppress=suppress
    def __enter__(self):
        self.events.append('boundary.enter')
        if self.fail: raise RuntimeError('synthetic boundary entry failed')
        return self
    def __exit__(self, *exc): self.events.append('boundary.exit'); return self.suppress


class FakeBootstrap:
    def __init__(self, events):
        self.events=events; self.actions=[]; self.approvals=[]; self.configurations=[]; self.quality_observations=[]
        # Minimal explicit fake of the ORIGINAL registered request fields the
        # launcher checks. This is not a valid Store or engineering receipt.
        self.original=dict(format='console-original-provenance/1',inputs=dict(
            handle=HANDLE,registration=dict(operation_id='fixed-original-register',expected_revision=1,
                payload=dict(request={'allowed_paths':['docs/welcome.md']},
                             work_package={'allowed_paths':['docs/welcome.md']}))))
    def __enter__(self): self.events.append('bootstrap.enter'); return self
    def __exit__(self, *exc): self.events.append('bootstrap.exit')
    def handle(self, action, payload):
        self.actions.append((action,copy.deepcopy(payload)))
        if action=='describe': return dict(handle=HANDLE, source='synthetic_fake')
        raise AssertionError('launcher must not automatically dispatch a mutation')
    def original_provenance(self): return copy.deepcopy(self.original)
    def provide_authorization(self, **request):
        self.approvals.append(copy.deepcopy(request)); return {'preserved':True}
    def configure_fixture_execution(self, **arguments):
        self.configurations.append(arguments); return {'configured':True,'execution_admission':'not_asserted'}
    def provide_quality_observation(self, **arguments):
        self.quality_observations.append(arguments)
        return {'engineering_acceptance':'not_verified','source':'synthetic-forwarding-fixture'}


class FakeServer:
    def __init__(self, events): self.events=events; self.timeout=None; self.requests=0
    def handle_request(self): self.events.append('server.request'); self.requests+=1


@unittest.skipUnless(os.environ.get('V4_ADMITTED_LAUNCHER_UNIT_FIXTURE')=='1',
                     'SOURCE ONLY; harness selection is NOT runtime admission')
class FixtureLauncherCompositionTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.directory=Path(temporary.name).resolve()
        for name in ('project','artifacts','assets'): (self.directory/name).mkdir()
        self.events=[]; self.controller=FakeBootstrap(self.events); self.server=FakeServer(self.events)
        self.args=dict(root=self.directory/'project',project_id='fixed-project',actor='fixed-owner',
            allowed_paths=['docs/welcome.md'],bootstrap_id='fixed-launcher',
            artifact_root=self.directory/'artifacts',asset_root=self.directory/'assets',port=18743)
        self.resources={'/':b'fixed page without capability'}
        self.bootstrap_calls=[]; self.server_calls=[]; self.asset_calls=[]
        self.bootstrap=self.patched('ConsoleBootstrap',side_effect=self.make_bootstrap)
        self.assets=self.patched('console_resources',side_effect=self.read_assets)
        self.open_server=self.patched('open_console_server',side_effect=self.server_context)
        self.identity=self.patched('_check_fixture_identity',return_value=None)

    def patched(self, name, **kwargs):
        patcher=patch.object(launcher,name,**kwargs)
        result=patcher.start();self.addCleanup(patcher.stop);return result

    def make_bootstrap(self, **arguments):
        self.events.append('bootstrap.construct');self.bootstrap_calls.append(arguments);return self.controller

    def read_assets(self, path):
        self.events.append('assets.read');self.asset_calls.append(path);return self.resources

    @contextmanager
    def server_context(self, **arguments):
        self.server_calls.append(arguments);self.events.append('server.enter')
        try: yield self.server
        finally: self.events.append('server.exit')

    def open(self, **changes):
        args=dict(self.args,serving_boundary=FakeBoundary(self.events));args.update(changes)
        return launcher.open_fixture_console(**args)

    def test_default_and_boolean_or_string_boundary_cannot_touch_resources_or_bind(self):
        for boundary in (None,True,False,'admitted'):
            with self.subTest(boundary=boundary),self.assertRaises((ValueError,TypeError)):
                with self.open(serving_boundary=boundary): self.fail('must not yield')
        self.assertEqual(self.events,[])
        self.bootstrap.assert_not_called();self.assets.assert_not_called();self.open_server.assert_not_called()
        self.identity.assert_not_called()

    def test_failed_boundary_entry_never_reads_assets_or_constructs_controller(self):
        with self.assertRaisesRegex(RuntimeError,'boundary entry'):
            with self.open(serving_boundary=FakeBoundary(self.events,fail=True)): pass
        self.assertEqual(self.events,['boundary.enter'])
        self.bootstrap.assert_not_called();self.assets.assert_not_called();self.open_server.assert_not_called()
        self.identity.assert_not_called()

    def test_invalid_fixed_fixture_port_or_callback_flag_cannot_open_service(self):
        malformed=dict(FIXTURE,command=['/bin/sh'])
        for changes in [dict(fixture=malformed),dict(fixture=FIXTURE,allowed_paths=['docs/other.md']),
                        dict(fixture=FIXTURE,invoke=True),dict(invoke=lambda request:None),
                        dict(port=0),dict(port=True),dict(fresh='recover')]:
            with self.subTest(changes=changes),self.assertRaises((ValueError,TypeError)):
                with self.open(**changes): self.fail('invalid fixed inputs must not yield')
        self.assertEqual(self.events,[])
        self.assets.assert_not_called();self.identity.assert_not_called();self.open_server.assert_not_called()

    def test_fixed_composition_defaults_to_restoration_and_no_execution(self):
        with self.open() as session:
            self.assertEqual(session.describe(),dict(handle=HANDLE,source='synthetic_fake'))
            self.assertEqual(session.original_provenance(),self.controller.original)
            self.assertFalse(self.controller.approvals);self.assertFalse(self.controller.configurations)
            with self.assertRaises(ValueError): session.enable_fixture_execution(handle=HANDLE)
            self.assertEqual(self.server.requests,0)
            self.assertFalse(self.bootstrap_calls[0]['fresh'])
            self.assertEqual(self.bootstrap_calls[0]['root'],self.args['root'])
            self.assertEqual(self.bootstrap_calls[0]['artifact_root'],self.args['artifact_root'])
            self.assertEqual(self.server_calls[0]['origin'],'http://127.0.0.1:18743')
            self.assertIs(self.server_calls[0]['controller'],self.controller)
            self.assertEqual(self.server_calls[0]['resources'],self.resources)
        self.assertEqual(self.events,['boundary.enter','assets.read','bootstrap.construct',
            'bootstrap.enter','server.enter','server.exit','bootstrap.exit','boundary.exit'])

    def test_capability_is_new_single_use_fragment_and_never_a_resource_or_provenance_field(self):
        with self.open() as session:
            capability=self.server_calls[0]['capability']
            self.assertRegex(capability,r'^[0-9a-f]{64}$')
            self.assertEqual(session.take_url(),'http://127.0.0.1:18743/#v4-cap='+capability)
            with self.assertRaises(ValueError): session.take_url()
            self.assertNotIn(capability,repr(self.resources));self.assertNotIn(capability,repr(session.original_provenance()))
        with self.open() as session:
            self.assertNotEqual(self.server_calls[-1]['capability'],capability)

    def test_asset_failure_and_controller_failure_release_entered_boundary(self):
        self.assets.side_effect=OSError('synthetic asset failure')
        with self.assertRaises(OSError):
            with self.open(): pass
        self.assertEqual(self.events,['boundary.enter','boundary.exit'])
        self.bootstrap.assert_not_called();self.open_server.assert_not_called()
        self.events.clear();self.assets.side_effect=self.read_assets
        self.bootstrap.side_effect=OSError('synthetic bootstrap construction failure')
        with self.assertRaises(OSError):
            with self.open(): pass
        self.assertEqual(self.events,['boundary.enter','assets.read','boundary.exit'])
        self.open_server.assert_not_called()

    def test_server_entry_failure_releases_controller_before_boundary(self):
        @contextmanager
        def refused(**arguments):
            self.events.append('server.bind.refused')
            raise OSError('synthetic bind failure; fake creates no socket')
            yield  # pragma: no cover - contextmanager shape, deliberately unreachable
        self.open_server.side_effect=refused
        with self.assertRaises(OSError):
            with self.open(): pass
        self.assertEqual(self.events[-3:],['server.bind.refused','bootstrap.exit','boundary.exit'])

    def test_body_exception_closes_server_before_releasing_controller_and_boundary(self):
        with self.assertRaisesRegex(RuntimeError,'synthetic body failure'):
            with self.open(): raise RuntimeError('synthetic body failure')
        self.assertEqual(self.events[-3:],['server.exit','bootstrap.exit','boundary.exit'])

    def test_boundary_cannot_suppress_original_unknown_exception(self):
        with self.assertRaisesRegex(OSError,'original unknown effect'):
            with self.open(serving_boundary=FakeBoundary(self.events,suppress=True)):
                raise OSError('original unknown effect')
        self.assertEqual(self.events[-3:],['server.exit','bootstrap.exit','boundary.exit'])

    def test_serving_failure_closes_owned_layers_without_retrying_request(self):
        with self.assertRaisesRegex(RuntimeError,'synthetic request failure'):
            with self.open() as session:
                with patch.object(self.server,'handle_request',side_effect=RuntimeError('synthetic request failure')) as request:
                    try: session.serve_once(timeout_seconds=.01)
                    finally: self.assertEqual(request.call_count,1)
        self.assertEqual(self.events[-3:],['server.exit','bootstrap.exit','boundary.exit'])

    def test_explicit_authorization_forwards_original_request_without_rebuilding_it(self):
        request=dict(operation_id='original-id',expected_revision=7,payload={'original':'finite-grant'})
        with self.open() as session:
            session.provide_authorization(handle=HANDLE,original_request=request)
            self.assertEqual(self.controller.approvals,[dict(handle=HANDLE,original_request=request)])
            self.assertFalse(self.controller.configurations);self.assertEqual(self.server.requests,0)

    def test_original_quality_bytes_requests_and_pins_forward_only_while_live(self):
        # Deliberately a forwarding fake, not a valid report/signature or Gate run.
        arguments=dict(handle=HANDLE,authority_sha256='a'*64,
            original_delivery_requests=dict(submission={'operation_id':'original-submit','payload':{'original':True}}),
            artifacts={'artifact':b'original artifact\x00bytes','gate':b'{"reported":"unchanged"}'},
            expected_hashes={'artifact':'b'*64,'gate':'c'*64})
        retained=copy.deepcopy(arguments)
        with self.open() as session:
            result=session.provide_quality_observation(**arguments)
            self.assertEqual(self.controller.quality_observations,[retained])
            self.assertEqual(result['engineering_acceptance'],'not_verified')
            arguments['artifacts']['artifact']=b'caller replacement'
            arguments['original_delivery_requests']['submission']['payload']['original']=False
            arguments['expected_hashes']['artifact']='d'*64
            self.assertEqual(self.controller.quality_observations,[retained])
            with patch.object(launcher.os,'getpid',return_value=os.getpid()+1):
                with self.assertRaises(ValueError): session.provide_quality_observation(**retained)
            self.assertEqual(self.controller.quality_observations,[retained])
            self.assertEqual(self.controller.actions,[]);self.assertFalse(self.controller.configurations)
            self.assertFalse(self.controller.approvals);self.assertEqual(self.server.requests,0)
        with self.assertRaises(ValueError): session.provide_quality_observation(**retained)
        self.assertEqual(self.controller.quality_observations,[retained])

    def test_fixed_fixture_and_callback_do_not_auto_configure_or_claim_admission(self):
        fixture=copy.deepcopy(FIXTURE);calls=[]
        def invoke(request): calls.append(request)
        with self.open(fixture=fixture,invoke=invoke) as session:
            self.assertFalse(self.controller.configurations)
            fixture['content']='caller changed after startup'
            result=session.enable_fixture_execution(handle=HANDLE)
            self.assertEqual(self.controller.configurations,[dict(FIXTURE,invoke=invoke)])
            self.assertEqual(result['execution_admission'],'not_asserted')
            self.assertEqual(calls,[])

    def test_missing_callback_and_changed_handle_cannot_enable_fixture(self):
        with self.open(fixture=copy.deepcopy(FIXTURE)) as session:
            with self.assertRaises(ValueError): session.enable_fixture_execution(handle=HANDLE)
        with self.open(fixture=copy.deepcopy(FIXTURE),invoke=lambda request:None) as session:
            with self.assertRaises(ValueError): session.enable_fixture_execution(handle='f'*32)
        self.assertFalse(self.controller.configurations)

    def test_bounded_serving_and_stop_never_claim_worker_termination(self):
        with self.open() as session:
            session.serve(max_requests=2,deadline_seconds=1)
            self.assertLessEqual(self.server.requests,2)
            session.request_stop();count=self.server.requests
            session.serve_once(timeout_seconds=.01)
            self.assertEqual(self.server.requests,count)
            self.assertFalse(self.controller.configurations);self.assertFalse(self.controller.approvals)
            self.assertEqual(self.controller.actions,[])

    def test_closed_or_forked_session_rejects_reuse_before_accept(self):
        with self.open() as session:
            with patch.object(launcher.os,'getpid',return_value=os.getpid()+1):
                with self.assertRaises(ValueError): session.serve_once(timeout_seconds=.01)
        with self.assertRaises(ValueError): session.describe()
        with self.assertRaises(ValueError): session.take_url()
        with self.assertRaises(ValueError): session.serve_once(timeout_seconds=.01)
        self.assertEqual(self.server.requests,0)


@unittest.skipUnless(os.environ.get('V4_ADMITTED_LAUNCHER_STORE_FIXTURE')=='1',
                     'SOURCE ONLY; future exact isolated Store harness required, no HTTP/OS admission')
class FixtureLauncherOriginalStoreTests(execution_fixture._ExecutionFixture):
    @contextmanager
    def serving(self, **changes):
        events=[];server=FakeServer(events)
        @contextmanager
        def no_socket(**arguments): yield server
        args=dict(root=self.root,project_id=self.project,actor='fixture-owner',
            allowed_paths=['docs/welcome.md'],bootstrap_id='fixture-durable-console',
            artifact_root=self.artifacts,asset_root=ROOT/'apps/resource-console',
            serving_boundary=FakeBoundary(events),
            fixture=dict(worker_id=self.worker_id,session_id=self.session_id,actor=self.actor,
                path=execution_fixture.OUTPUT,content=execution_fixture.CONTENT,lease_seconds=180,timeout=20))
        args.update(changes)
        with patch.object(launcher,'open_console_server',side_effect=no_socket):
            with launcher.open_fixture_console(**args) as session: yield session

    def test_real_original_store_reopen_does_not_recreate_invocation_or_rewrite_requests(self):
        self.authorize();self.configure()
        original=self.controller.original_provenance();before=self.state_path.read_bytes()
        retained=self.private_chain();self.controller.close()
        with self.serving() as session:
            self.assertEqual(session.original_provenance(),original)
            with self.assertRaises(ValueError): session.enable_fixture_execution(handle=self.handle)
        self.assertEqual(before,self.state_path.read_bytes());self.assertEqual(retained,self.private_chain())
        self.assertEqual(self.calls,[])

    def test_unknown_original_attempt_survives_launcher_rebind_without_repeat(self):
        self.authorize()
        def unknown(invocation):
            self.calls.append(copy.deepcopy(invocation))
            raise OSError('synthetic unknown; no no-effect inference')
        self.configure(invoke=unknown)
        with self.assertRaises(OSError): self.execute()
        original=self.controller.original_provenance();before=self.state_path.read_bytes()
        self.controller.close();count=len(self.calls)
        with self.serving(invoke=unknown) as session:
            self.assertEqual(session.original_provenance(),original)
            status=session.enable_fixture_execution(handle=self.handle)
            self.assertTrue(status['reconciliation_required']);self.assertFalse(status['can_execute'])
            self.assertEqual(session.original_provenance(),original)
        self.assertEqual(len(self.calls),count);self.assertEqual(before,self.state_path.read_bytes())

    def test_fresh_cannot_replace_existing_real_request_history(self):
        self.authorize();self.configure();self.controller.close()
        retained=self.private_chain();before=self.state_path.read_bytes()
        with self.assertRaises(ValueError):
            with self.serving(fresh=True): pass
        self.assertEqual(retained,self.private_chain());self.assertEqual(before,self.state_path.read_bytes())


if __name__=='__main__': unittest.main()
