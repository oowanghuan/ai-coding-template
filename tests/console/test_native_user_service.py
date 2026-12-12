"""Prepared source cases; fake cgroup/systemd facts are NOT execution admission.

Only owned temporary files and pure APIs are used. No systemd, SSH, provider,
kernel cgroup, real listener, checker child or recovery runs. Explicit suite
selection must not discover imported old fixture classes a second time.
"""
from contextlib import contextmanager
import copy
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import test_native_cgroup as old_domain
import test_expense_checker as old_checker
import test_native_capture as old_capture
import test_native_check_result as old_result
from framework.adapters import native_cgroup as domain
from framework.lite import native_user_service as product
from framework.lite.console_native import UbuntuNativeLauncher
from framework.quality import expense_checker as checker


def service_fixture():
    """Fabricated ORIGINAL-shaped records, not real service/readiness evidence."""
    unit=dict(format='native-user-service-unit/1',unit=domain.SERVICE_UNIT,
        invocation_id='1'*32,boot_id='11111111-2222-3333-4444-555555555555',
        control_group=domain.SERVICE_RELATIVE,main_pid=42,main_start_ticks=123,
        unit_identity=dict(device=2,inode=3),created_at='2026-12-07T00:00:00Z',
        expires_at='2026-12-07T00:15:00Z',review_sha256='d'*64,
        properties_stdout='',properties_stderr='',properties_exit_code=0)
    props=dict(domain.SERVICE_PROPERTIES,InvocationID=unit['invocation_id'],MainPID='42',
        ControlGroup=domain.SERVICE_RELATIVE,DelegateControllers='memory pids')
    unit['properties_stdout']=''.join(k+'='+v+'\n' for k,v in props.items())
    raw={'service-unit-observation':domain.canonical(unit)}
    intent=dict(format='native-user-service-layout-intent/1',unit_observation_sha256=domain.sha(raw['service-unit-observation']),
        invocation_id=unit['invocation_id'],boot_id=unit['boot_id'],unit_identity=unit['unit_identity'],
        supervisor=str(domain.SERVICE_SUPERVISOR),pid=42,start_ticks=123)
    raw['service-layout-intent']=domain.canonical(intent)
    created=dict(format='native-user-service-leaf-created/1',intent_sha256=domain.sha(raw['service-layout-intent']),
        unit_identity=unit['unit_identity'],supervisor_identity=dict(device=2,inode=4))
    raw['service-leaf-created']=domain.canonical(created)
    observed=dict(format='native-user-service-layout-observed/1',intent_sha256=domain.sha(raw['service-layout-intent']),
        created_sha256=domain.sha(raw['service-leaf-created']),unit_identity=unit['unit_identity'],
        supervisor_identity=created['supervisor_identity'],pid=42,start_ticks=123,
        invocation_id=unit['invocation_id'],boot_id=unit['boot_id'],unit_procs='',supervisor_procs='42\n',
        membership='0::'+domain.SERVICE_RELATIVE+'/supervisor\n',subtree_control='memory pids\n')
    raw['service-layout-observed']=domain.canonical(observed)
    service=dict(format='native-user-service-generation/1',unit=unit['unit'],invocation_id=unit['invocation_id'],
        boot_id=unit['boot_id'],main_pid=42,main_start_ticks=123,unit_identity=unit['unit_identity'],
        supervisor_identity=created['supervisor_identity'],expires_at=unit['expires_at'],
        review_sha256=unit['review_sha256'],records_sha256={k:domain.sha(v) for k,v in raw.items()})
    return service,raw


class NativeUserServiceDomainTests(unittest.TestCase):
    setUp=old_domain.NativeCgroupTests.setUp

    def v2(self):
        service,raw=service_fixture()
        return dict(self.registration,format='native-cgroup-registration/2',service=service,
                    parent_identity=service['unit_identity']),raw

    def receipt(self):
        values=old_domain.NativeCgroupTests.receipts(self)
        registration,raw=self.v2();pin=domain.sha(domain.canonical(registration))
        values['domain-intent']=dict(values['domain-intent'],format='native-cgroup-intent/2',
            registration=registration,registration_sha256=pin)
        values['joined']['membership']='0::'+domain.SERVICE_RELATIVE+'/'+values['domain-intent']['name']+'\n'
        for name,value in values.items():(self.root/(name+'.json')).write_bytes(domain.canonical(value))
        for name,data in raw.items():(self.root/(name+'.json')).write_bytes(data)
        return registration,pin,values,raw

    def test_old_v1_parent_and_receipt_remain_explicit(self):
        old_domain.NativeCgroupTests.receipts(self)
        value=domain.observe_domain(self.root,registration_sha256=self.pin)
        self.assertEqual(value['format'],'native-cgroup-observation/1')
        self.assertEqual(domain.domain_parent(self.registration),domain.PARENT)
        self.assertNotIn('service',value['registration'])

    def test_v2_complete_original_records_still_not_strong_recovery(self):
        registration,pin,_,raw=self.receipt()
        value=domain.observe_domain(self.root,registration_sha256=pin)
        self.assertEqual(value['format'],'native-cgroup-observation/2')
        self.assertEqual(value['registration'],registration)
        self.assertEqual(domain.domain_parent(registration),domain.SERVICE_PARENT)
        for key in ('writer_stop_confirmed','execution_admitted'):self.assertIs(value[key],False)
        self.assertEqual(value['external_effects'],'unverified')
        self.assertEqual(set(raw),set(domain.SERVICE_FILES))

    def test_v2_missing_layout_or_changed_original_raw_rejected(self):
        _,pin,_,raw=self.receipt()
        for name,data in raw.items():
            path=self.root/(name+'.json');path.unlink()
            with self.subTest(name=name),self.assertRaises((ValueError,OSError)):
                domain.observe_domain(self.root,registration_sha256=pin)
            path.write_bytes(data+b' ')
            with self.assertRaises(ValueError):domain.observe_domain(self.root,registration_sha256=pin)
            path.write_bytes(data)

    def test_v1_cannot_carry_service_and_v2_cannot_omit_it(self):
        registration,_=self.v2()
        for value in (dict(registration,format='native-cgroup-registration/1'),
                      {k:v for k,v in registration.items() if k!='service'},
                      dict(registration,format='native-cgroup-registration/3')):
            with self.subTest(format=value['format']),self.assertRaises(ValueError):domain.validate_registration(value)

    def test_layout_mainpid_membership_or_creator_drift_even_with_new_raw_pin_refused(self):
        for field,value in (('pid',True),('membership','0::'+domain.RELATIVE_PARENT+'\n'),
                            ('unit_procs','42\n'),('created_sha256','0'*64)):
            service,raw=service_fixture();row=domain.strict_json(raw['service-layout-observed']);row[field]=value
            raw['service-layout-observed']=domain.canonical(row)
            service['records_sha256']['service-layout-observed']=domain.sha(raw['service-layout-observed'])
            with self.subTest(field=field),self.assertRaises(ValueError):domain.service_records(service,raw)

    def test_changed_properties_or_generation_not_accepted_as_current(self):
        service,raw=service_fixture();domain.service_records(service,raw)
        for field,value in (('invocation_id','2'*32),('main_start_ticks',124),('boot_id','2'*36),
                            ('unit_identity',{'device':2,'inode':True})):
            changed=copy.deepcopy(service);changed[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):domain.service_records(changed,raw)

    def test_child_deadline_is_minimum_of_original_grant_and_service(self):
        registration,_=self.v2()
        self.assertEqual(domain.launch_expiry(registration),domain.expiry('2026-12-07T00:15:00Z'))
        registration['expires_at']='2026-12-07T00:01:00Z'
        self.assertEqual(domain.launch_expiry(registration),domain.expiry(registration['expires_at']))
        self.assertEqual(domain.launch_expiry(self.registration),domain.expiry(self.registration['expires_at']))

    def test_registration_v2_pins_original_service_files_without_changing_fixed_command(self):
        registration,raw=self.v2()
        value=dict(format='native-cgroup-launch/2',operation_id='original-launch',authority=registration['authority'],
            workspace=registration['workspace'],selection={'adapter_id':'codex','agent_tool':'codex','model':None},
            work_package_id='original-wp',baseline_sha='a'*40,prompt_sha256=domain.PROMPT_SHA,
            expires_at=registration['expires_at'],parent_identity=registration['parent_identity'],
            review_sha256='d'*64,wrapper_sha256='e'*64,service=registration['service'])
        args=domain.executor_configuration(domain.canonical(value))
        for name,data in raw.items():self.assertEqual(args['pinned_files'][str(domain.SERVICE_RECORDS/(name+'.json'))],domain.sha(data))
        self.assertEqual(args['argv'][:5],[domain.PYTHON,'-I','-B','-S',str(domain.WRAPPER)])
        value['format']='native-cgroup-launch/1'
        with self.assertRaises(ValueError):domain.executor_configuration(domain.canonical(value))


class NativeUserServiceCompositionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.records=self.root/'service';self.records.mkdir()
        self.parent=self.root/'owned-unit';self.parent.mkdir();self.leaf=self.parent/'supervisor'
        self.service,self.raw=service_fixture();self.unit=domain.strict_json(self.raw['service-unit-observation'])
        self.pid=4242  # Synthetic host MainPID; the isolated test harness itself is PID1.
        self.unit['main_pid']=self.pid;self.unit['unit_identity']=domain.identity(self.parent.stat())
        self.unit['review_sha256']=domain.sha(b'explicit synthetic review, NOT admission')
        self.unit['properties_stdout']=self.unit['properties_stdout'].replace('MainPID=42\n','MainPID='+str(self.pid)+'\n')
        self.raw_unit=domain.canonical(self.unit)
        (self.records/'service-unit-observation.json').write_bytes(self.raw_unit)
        (self.records/'service-review.json').write_bytes(b'explicit synthetic review, NOT admission')
        self.patches=[]
        for target,kwargs in ((domain,{'SERVICE_RECORDS':self.records,'SERVICE_PARENT':self.parent,'SERVICE_SUPERVISOR':self.leaf}),):
            patcher=patch.multiple(target,**kwargs);patcher.start();self.addCleanup(patcher.stop)
        clock=patch.object(product.time,'time',return_value=domain.expiry('2026-12-07T00:00:10Z'))
        clock.start();self.addCleanup(clock.stop)
        self.args=dict(unit_observation_sha256=domain.sha(self.raw_unit),service_review_sha256=self.unit['review_sha256'])
        self.calls=[];self.moved=False;self.controllers=False
        # Patch only this product module's OS view, never the shared stdlib:
        # owned fixture files/other test classes retain their actual PID.
        os_proxy=SimpleNamespace(**{name:getattr(os,name) for name in dir(os)})
        os_proxy.getpid=lambda:self.pid
        local_os=patch.object(product,'os',os_proxy);local_os.start();self.addCleanup(local_os.stop)

    def read(self,path,limit=8192):
        if path==self.parent/'cgroup.procs':return b'' if self.moved else str(self.pid).encode()+b'\n'
        if path==self.leaf/'cgroup.procs':return str(self.pid).encode()+b'\n'
        if path==self.parent/'cgroup.controllers':return b'memory pids\n'
        if path==self.parent/'cgroup.subtree_control':return b'memory pids\n' if self.controllers else b'\n'
        if path==Path('/proc')/str(self.pid)/'cgroup':return ('0::'+domain.SERVICE_RELATIVE+('/supervisor' if self.moved else '')+'\n').encode()
        raise AssertionError('unexpected kernel read: '+str(path))

    def write(self,unit,path,raw,leaf):
        self.assertTrue((self.records/'service-layout-intent.json').exists())
        self.assertTrue((self.records/'service-leaf-created.json').exists())
        self.calls.append((path,raw))
        if path==self.leaf/'cgroup.procs':self.moved=True
        elif path==self.parent/'cgroup.subtree_control':self.controllers=True
        else:raise AssertionError('shared-parent write')

    def prepare(self):
        with patch.object(product,'_same_unit'),patch.object(domain,'kernel_read',side_effect=self.read), \
                patch.object(product,'_write_unit',side_effect=self.write),patch.object(domain,'service_live'):
            return product.prepare_supervisor(**self.args)

    def test_fixed_layout_journal_before_effect_and_four_records_retained(self):
        service=self.prepare()
        self.assertEqual(self.calls,[(self.leaf/'cgroup.procs',str(self.pid).encode()+b'\n'),
                                   (self.parent/'cgroup.subtree_control',b'+memory +pids\n')])
        raw={name:(self.records/(name+'.json')).read_bytes() for name in domain.SERVICE_FILES}
        domain.service_records(service,raw)
        self.assertEqual(service['records_sha256'],{name:domain.sha(data) for name,data in raw.items()})

    def test_previous_layout_intent_blocks_before_move_and_no_new_id(self):
        (self.records/'service-layout-intent.json').write_bytes(b'{"unknown":true}')
        with self.assertRaises(ValueError):self.prepare()
        self.assertEqual(self.calls,[]);self.assertFalse(self.leaf.exists())
        self.assertEqual((self.records/'service-layout-intent.json').read_bytes(),b'{"unknown":true}')

    def test_layout_response_loss_retains_intent_inode_and_never_adopts(self):
        with patch.object(product,'_same_unit'),patch.object(domain,'kernel_read',side_effect=self.read), \
                patch.object(product,'_write_unit',side_effect=OSError('fake lost move response')):
            with self.assertRaises(OSError):product.prepare_supervisor(**self.args)
        self.assertTrue(self.leaf.is_dir());self.assertTrue((self.records/'service-leaf-created.json').exists())
        self.assertFalse((self.records/'service-layout-observed.json').exists())
        with self.assertRaises(ValueError):self.prepare()

    def test_wrong_pin_or_expired_original_observation_has_no_layout_effect(self):
        self.args['unit_observation_sha256']='0'*64
        with self.assertRaises(ValueError):self.prepare()
        self.args['unit_observation_sha256']=domain.sha(self.raw_unit)
        with patch.object(product.time,'time',return_value=domain.expiry(self.unit['expires_at'])):
            with self.assertRaises(ValueError):self.prepare()
        self.assertFalse(self.leaf.exists());self.assertEqual(self.calls,[])

    def test_old_cross_delegation_membership_refused_before_intent(self):
        original=self.read
        def wrong(path,limit=8192):
            return b'0::/user.slice/session-ssh.scope\n' if path.name=='cgroup' else original(path,limit)
        with patch.object(product,'_same_unit'),patch.object(domain,'kernel_read',side_effect=wrong):
            with self.assertRaises(ValueError):product.prepare_supervisor(**self.args)
        self.assertFalse((self.records/'service-layout-intent.json').exists())

    def test_product_entry_composes_original_native_console_without_automatic_operations(self):
        events=[];session=Mock();launcher=object();service=self.service
        @contextmanager
        def boundary():
            events.append('boundary-enter')
            try:yield
            finally:events.append('boundary-exit')
        @contextmanager
        def console(**kwargs):
            events.append('console-enter');self.forwarded=kwargs
            try:yield session
            finally:events.append('console-exit')
        with patch.object(product,'prepare_supervisor',return_value=service), \
                patch.object(UbuntuNativeLauncher,'from_user_service_deployment',return_value=launcher) as factory, \
                patch.object(product,'open_native_console',side_effect=console),patch.object(domain,'service_live'):
            with product.open_native_user_service_console(**self.args,original_setup_bytes=b'original',expected_sha256='a'*64,
                    asset_root='/fixed/assets',serving_boundary=boundary(),host_id='host-ubuntu',selection={'adapter_id':'codex'},
                    deployment={'operation_id':'original-launch','review_sha256':'b'*64,'wrapper_sha256':'c'*64},
                    worker={'worker_id':'original-worker'}) as value:
                session.assert_not_called();self.assertEqual(session.method_calls,[])
                value.provide_authorization(handle='original',original_request={'original':'bounded'})
                value.configure_capture(bridge='trusted-original')
                value.capture_inputs(handle='original',confirm=True)
            with self.assertRaises(ValueError):value.describe()
        self.assertEqual(events,['boundary-enter','console-enter','console-exit','boundary-exit'])
        self.assertIs(self.forwarded['launcher'],launcher)
        self.assertEqual(factory.call_args.kwargs['project_root'],domain.BASE/'project')
        self.assertEqual(factory.call_args.kwargs['deployment']['service'],service)
        self.assertEqual([call[0] for call in session.method_calls],['provide_authorization','configure_capture','capture_inputs'])

    def test_no_serving_boundary_no_layout_or_listener(self):
        with patch.object(product,'prepare_supervisor') as prepare,patch.object(product,'open_native_console') as open_console:
            with self.assertRaises(ValueError):
                with product.open_native_user_service_console(**self.args,original_setup_bytes=b'',expected_sha256='a'*64,
                        asset_root='/fixed/assets',serving_boundary=None,host_id='host',selection={},deployment={},worker={}):pass
        prepare.assert_not_called();open_console.assert_not_called()

    def test_session_deadline_fork_generation_drift_refuse_new_actions(self):
        session=Mock();value=product.UserServiceSession(session,self.service)
        with patch.object(domain,'service_live',side_effect=ValueError('changed original inode')):
            with self.assertRaises(ValueError):value.describe()
        with patch.object(product.time,'time',return_value=domain.expiry(self.service['expires_at'])):
            with self.assertRaises(ValueError):value.serve_once()
        value._pid=-1
        with self.assertRaises(ValueError):value.configure_capture(bridge='unused')
        self.assertEqual(session.method_calls,[])


class NativeUserServiceCheckerInputsTests(unittest.TestCase):
    setUp=old_checker.ExpenseCheckerTests.setUp
    publish=old_checker.ExpenseCheckerTests.publish

    def upgraded(self):
        service,_=service_fixture()
        self.observed['format']='native-cgroup-observation/2'
        self.observed['registration'].update(format='native-cgroup-registration/2',service=service)
        raw=checker.encoded(self.observed);(self.input/'source-receipt.json').write_bytes(raw)
        self.manifest.update(format='expense-check-input/2',source_receipt_sha256=checker.digest(raw))
        return self.publish()

    def test_explicit_service_inputs_parse_without_starting_checker(self):
        pin=self.upgraded()
        with patch.object(checker.subprocess,'Popen',side_effect=AssertionError('no checker execution')):
            value,files,cases=checker.load_manifest(pin)
        self.assertEqual(value['format'],'expense-check-input/2');self.assertEqual(len(files),8);self.assertEqual(len(cases),6)
        self.assertIs(checker.parsed(files['source-receipt.json'])['writer_stop_confirmed'],False)

    def test_service_input_cannot_downgrade_manifest_or_observation(self):
        self.upgraded();self.manifest['format']='expense-check-input/1'
        with self.assertRaises(ValueError):checker.load_manifest(self.publish())
        self.manifest['format']='expense-check-input/2';self.observed['format']='native-cgroup-observation/1'
        raw=checker.encoded(self.observed);(self.input/'source-receipt.json').write_bytes(raw)
        self.manifest['source_receipt_sha256']=checker.digest(raw)
        with self.assertRaises(ValueError):checker.load_manifest(self.publish())

    def test_missing_service_layout_pin_or_self_stop_assertion_refused(self):
        for kind in ('missing-layout','self-stop'):
            self.upgraded()
            if kind=='missing-layout':del self.observed['registration']['service']['records_sha256']['service-leaf-created']
            else:self.observed['writer_stop_confirmed']=True
            raw=checker.encoded(self.observed);(self.input/'source-receipt.json').write_bytes(raw)
            self.manifest['source_receipt_sha256']=checker.digest(raw)
            with self.subTest(kind=kind),self.assertRaises(ValueError):checker.load_manifest(self.publish())


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires exact admitted owned-fixture domain')
class NativeUserServiceCaptureTests(unittest.TestCase):
    """Real owned Git/Store/checkpoint and fixed local fixture, fake native OS.

    This uses the existing capture fixture process inside the future admitted
    domain; it is not Codex or a service/cgroup canary. Checker process transport
    is explicitly fake, while the producer and reader operate original bytes.
    """
    produce=old_result.NativeCheckResultTests.produce
    read=old_result.NativeCheckResultTests.read

    def setUp(self):
        self.fixture=old_capture.NativeCaptureTests('test_actual_preservation_and_exact_eight_parser_inputs')
        self.addCleanup(self.fixture.doCleanups);self.fixture.setUp()
        executor,record=self.fixture.finished()
        service,raw=service_fixture()
        self.fixture.source['domain_raw'].update(raw)
        observed=checker.parsed(self.fixture.source['observation'])
        observed['format']='native-cgroup-observation/2'
        observed['registration'].update(format='native-cgroup-registration/2',service=service)
        observed['registration_sha256']=domain.sha(domain.canonical(observed['registration']))
        observed['evidence_sha256']=domain.sha(domain.canonical({k:domain.sha(v)
            for k,v in self.fixture.source['domain_raw'].items()}))
        self.fixture.source['observation']=domain.canonical(observed)
        self.request,self.result=self.fixture.save(executor,record)
        self.inputs=self.fixture.exports/self.result['relative_path']/'inputs'
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.parent=Path(temp.name).resolve();self.output=self.parent/'expense-check'
        self.cases=checker.parsed((self.inputs/'acceptance-cases.json').read_bytes())['cases']

    def test_v2_capture_to_checker_producer_and_reader_keeps_source_unknown(self):
        self.assertEqual(checker.parsed((self.inputs/'expense-check.json').read_bytes())['format'],'expense-check-input/2')
        root=self.fixture.exports/self.result['relative_path']/'provenance/domain'
        for name in domain.SERVICE_FILES:
            self.assertEqual(domain.sha((root/(name+'.json')).read_bytes()),self.request['domain_raw_sha256'][name])
        self.produce();before=self.fixture.state();value=self.read()
        self.assertEqual((value['status'],value['passed'],value['total']),('passed',6,6))
        self.assertIs(value['source_stop_verified'],False);self.assertIs(value['engineering_accepted'],False)
        self.assertEqual(self.fixture.state(),before);self.assertEqual(before['deliveries'],{})

    def test_v2_changed_original_layout_prevents_result_read_no_recovery_or_submit(self):
        self.produce();before=self.fixture.state()
        path=self.fixture.exports/self.result['relative_path']/'provenance/domain/service-leaf-created.json'
        path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaises(ValueError):self.read()
        self.assertEqual(self.fixture.state(),before);self.assertEqual(before['deliveries'],{})
