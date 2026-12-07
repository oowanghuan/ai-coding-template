"""Fixed owned-user-service -> original native website composition (SOURCE).

The independently reviewed outside manager starts the ONE fixed unit and saves
its original systemctl observation and external review before this entry. This
module runs as that unit's original MainPID, never through an SSH process moved
across delegation boundaries. It changes only that unit's own cgroup tree.

No systemd command, model, worker registration, grant or recovery is issued here.
The proposed 96-PID/2560MiB/900s service is NOT admitted by the smaller no-model
canary. Its watchdog is a service lifetime limit, never task authorization.
The original task keeps its own grant and 240s/64-PID/2GiB child limits.

Partial layout is deliberately not adopted: its immutable intent and created
inode remain for the manager's original-generation reconciliation. Closing this
website stops accepting requests, not all writers. No sealed_and_stopped fact is
manufactured; cgroup escape/DBus/descriptor exclusion and the protected checker
domain still need independent exact runtime evidence and a strong observer.
"""
from contextlib import contextmanager, nullcontext
import copy
import math
import os
from pathlib import Path
import re
import stat
import sys
import time

from framework.adapters import native_cgroup as domain
from framework.lite.console_fixture_launcher import _boundary_lifetime
from framework.lite.console_native import UbuntuNativeLauncher
from framework.lite.native_console import open_native_console


def _unit(pin, review_pin):
    """Read only fixed manager output; no arbitrary path or process query."""
    domain.require(type(pin) is str and domain.HASH.fullmatch(pin)
        and type(review_pin) is str and domain.HASH.fullmatch(review_pin))
    domain.directory(domain.SERVICE_RECORDS)
    domain.require(set(p.name for p in domain.SERVICE_RECORDS.iterdir())=={
        'service-unit-observation.json','service-review.json'})
    raw=domain.read_regular(domain.SERVICE_RECORDS/'service-unit-observation.json')
    review=domain.read_regular(domain.SERVICE_RECORDS/'service-review.json')
    domain.require(domain.sha(raw)==pin and domain.sha(review)==review_pin)
    unit=domain.strict_json(raw)
    domain.require(type(unit) is dict and set(unit)=={'format','unit','invocation_id','boot_id','control_group',
        'main_pid','main_start_ticks','unit_identity','created_at','expires_at','review_sha256',
        'properties_stdout','properties_stderr','properties_exit_code'})
    domain.require(unit['format']=='native-user-service-unit/1' and unit['unit']==domain.SERVICE_UNIT
        and unit['control_group']==domain.SERVICE_RELATIVE and unit['review_sha256']==review_pin
        and domain.canonical(unit)==raw
        and type(unit['invocation_id']) is str and re.fullmatch('[0-9a-f]{32}',unit['invocation_id'])
        and type(unit['boot_id']) is str and re.fullmatch('[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}',unit['boot_id'])
        and type(unit['main_pid']) is int and unit['main_pid']>1
        and type(unit['main_start_ticks']) is int and unit['main_start_ticks']>0
        and type(unit['unit_identity']) is dict and set(unit['unit_identity'])=={'device','inode'}
        and all(type(v) is int and v>0 for v in unit['unit_identity'].values())
        and 0<domain.expiry(unit['expires_at'])-domain.expiry(unit['created_at'])<=900
        and domain.expiry(unit['created_at'])<=time.time()<domain.expiry(unit['expires_at'])
        and type(unit['properties_exit_code']) is int and unit['properties_exit_code']==0
        and unit['properties_stderr']=='' and type(unit['properties_stdout']) is str)
    props={}
    for line in unit['properties_stdout'].splitlines():
        key,value=line.split('=',1);domain.require(key not in props);props[key]=value
    domain.require(all(props.get(k)==v for k,v in domain.SERVICE_PROPERTIES.items())
        and props.get('InvocationID')==unit['invocation_id']
        and props.get('MainPID')==str(unit['main_pid']) and props.get('ControlGroup')==domain.SERVICE_RELATIVE
        and set(props.get('DelegateControllers','').split())=={'memory','pids'})
    return unit,raw


def _same_unit(unit):
    domain.require(sys.platform=='linux' and os.getuid()==1000 and os.getpid()==unit['main_pid']
        and domain.process_start(os.getpid())==unit['main_start_ticks']
        and domain.kernel_read(Path('/proc/sys/kernel/random/boot_id'),64)==(unit['boot_id']+'\n').encode()
        and domain.identity(domain.directory(domain.SERVICE_PARENT).stat())==unit['unit_identity'])


def _write_unit(unit, path, raw, leaf_identity=None):
    """Exactly two kernel files; no shared-parent write and no PID argument."""
    _same_unit(unit)
    domain.require(time.time()<domain.expiry(unit['expires_at']))
    allowed={domain.SERVICE_SUPERVISOR/'cgroup.procs':str(os.getpid()).encode()+b'\n',
             domain.SERVICE_PARENT/'cgroup.subtree_control':b'+memory +pids\n'}
    domain.require(path in allowed and raw==allowed[path] and leaf_identity is not None
        and domain.identity(domain.directory(domain.SERVICE_SUPERVISOR).stat())==leaf_identity)
    parent=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        expected=leaf_identity if path.parent==domain.SERVICE_SUPERVISOR else unit['unit_identity']
        domain.require(domain.identity(os.fstat(parent))==expected)
        fd=os.open(path.name,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
        try:domain.require(os.write(fd,raw)==len(raw))
        finally:os.close(fd)
    finally:os.close(parent)


def prepare_supervisor(*, unit_observation_sha256, service_review_sha256):
    """One original layout attempt. Failure preserves intent, never retries."""
    unit,raw=_unit(unit_observation_sha256,service_review_sha256)
    _same_unit(unit)
    own=Path('/proc')/str(os.getpid())/'cgroup'
    domain.require(domain.kernel_read(own)==('0::'+domain.SERVICE_RELATIVE+'\n').encode()
        and domain.kernel_read(domain.SERVICE_PARENT/'cgroup.procs')==str(os.getpid()).encode()+b'\n'
        and domain.kernel_read(domain.SERVICE_PARENT/'cgroup.subtree_control').strip()==b''
        and {b'memory',b'pids'}<=set(domain.kernel_read(domain.SERVICE_PARENT/'cgroup.controllers').split()))
    # Refuse a prior subtree, including an unrecorded/partial previous attempt.
    domain.require(not any(p.is_dir() or p.is_symlink() for p in domain.SERVICE_PARENT.iterdir()))
    intent=dict(format='native-user-service-layout-intent/1',unit_observation_sha256=domain.sha(raw),
        invocation_id=unit['invocation_id'],boot_id=unit['boot_id'],unit_identity=unit['unit_identity'],
        supervisor=str(domain.SERVICE_SUPERVISOR),pid=unit['main_pid'],start_ticks=unit['main_start_ticks'])
    intent_pin=domain.save_new(domain.SERVICE_RECORDS,'service-layout-intent.json',intent)
    _same_unit(unit);domain.require(time.time()<domain.expiry(unit['expires_at']))
    domain.SERVICE_SUPERVISOR.mkdir()
    leaf=domain.identity(domain.directory(domain.SERVICE_SUPERVISOR).stat())
    created_pin=domain.save_new(domain.SERVICE_RECORDS,'service-leaf-created.json',dict(
        format='native-user-service-leaf-created/1',intent_sha256=intent_pin,
        unit_identity=unit['unit_identity'],supervisor_identity=leaf))
    _write_unit(unit,domain.SERVICE_SUPERVISOR/'cgroup.procs',str(os.getpid()).encode()+b'\n',leaf)
    domain.require(domain.kernel_read(domain.SERVICE_PARENT/'cgroup.procs')==b'')
    _write_unit(unit,domain.SERVICE_PARENT/'cgroup.subtree_control',b'+memory +pids\n',leaf)
    observed=dict(format='native-user-service-layout-observed/1',intent_sha256=intent_pin,created_sha256=created_pin,
        unit_identity=unit['unit_identity'],supervisor_identity=leaf,pid=unit['main_pid'],
        start_ticks=unit['main_start_ticks'],invocation_id=unit['invocation_id'],boot_id=unit['boot_id'],
        unit_procs=domain.kernel_read(domain.SERVICE_PARENT/'cgroup.procs').decode('ascii'),
        supervisor_procs=domain.kernel_read(domain.SERVICE_SUPERVISOR/'cgroup.procs').decode('ascii'),
        membership=domain.kernel_read(own).decode('ascii'),
        subtree_control=domain.kernel_read(domain.SERVICE_PARENT/'cgroup.subtree_control').decode('ascii'))
    domain.save_new(domain.SERVICE_RECORDS,'service-layout-observed.json',observed)
    service=dict(format='native-user-service-generation/1',unit=unit['unit'],invocation_id=unit['invocation_id'],
        boot_id=unit['boot_id'],main_pid=unit['main_pid'],main_start_ticks=unit['main_start_ticks'],
        unit_identity=unit['unit_identity'],supervisor_identity=leaf,expires_at=unit['expires_at'],
        review_sha256=service_review_sha256,records_sha256={name:domain.sha(domain.read_regular(
            domain.SERVICE_RECORDS/(name+'.json'))) for name in domain.SERVICE_FILES})
    domain.service_live(service)
    return service


class UserServiceSession:
    """Same native facade; generation/expiry guard on NEW actions and accepts.

    An in-flight call may outlast this guard; the original child deadline and
    external exact-generation service watchdog must bound it. This wrapper
    cannot claim to preempt calls or stop all writers when its context closes.
    """
    def __init__(self, session, service):
        self._session=session;self._service=copy.deepcopy(service);self._pid=os.getpid();self._closed=False
    def _alive(self):
        domain.require(not self._closed and os.getpid()==self._pid
            and time.time()<domain.expiry(self._service['expires_at']))
        domain.service_live(self._service)
    def take_url(self):
        self._alive();return self._session.take_url()
    def describe(self):
        self._alive();return self._session.describe()
    def original_provenance(self):
        self._alive();return self._session.original_provenance()
    def provide_authorization(self, *, handle, original_request):
        self._alive();return self._session.provide_authorization(handle=handle,original_request=original_request)
    def configure_capture(self, *, bridge):
        self._alive();return self._session.configure_capture(bridge=bridge)
    def configure_check_driver(self, **dependencies):
        self._alive();return self._session.configure_check_driver(**dependencies)
    def capture_inputs(self, *, handle, confirm):
        self._alive();return self._session.capture_inputs(handle=handle,confirm=confirm)
    def configure_completion(self, *, reader, recovery, expected_result_sha256, recovery_review_sha256,
                             worker_id, session_id, actor, lease_seconds=600):
        self._alive();return self._session.configure_completion(reader=reader,recovery=recovery,
            expected_result_sha256=expected_result_sha256,recovery_review_sha256=recovery_review_sha256,
            worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds)
    def serve_once(self, *, timeout_seconds=.25):
        self._alive()
        domain.require(type(timeout_seconds) in (int,float) and math.isfinite(timeout_seconds) and 0<timeout_seconds<=1)
        left=domain.expiry(self._service['expires_at'])-time.time();domain.require(left>0)
        return self._session.serve_once(timeout_seconds=min(timeout_seconds,left))

    def configure_completion_observer(self, *, reader, observer, expected_result_sha256,
                                      recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        self._alive()
        return self._session.configure_completion_observer(reader=reader,observer=observer,
            expected_result_sha256=expected_result_sha256,recovery_review_sha256=recovery_review_sha256,
            worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds)
    def serve(self, *, max_requests=64, deadline_seconds=60):
        self._alive()
        domain.require(type(max_requests) is int and 1<=max_requests<=4096
            and type(deadline_seconds) in (int,float) and math.isfinite(deadline_seconds) and 0<deadline_seconds<=900)
        end=time.monotonic()+min(deadline_seconds,domain.expiry(self._service['expires_at'])-time.time())
        count=0
        while count<max_requests and time.monotonic()<end:
            if not self.serve_once(timeout_seconds=min(.25,end-time.monotonic())):break
            count+=1
        return count
    def request_stop(self):
        domain.require(not self._closed and os.getpid()==self._pid)
        return self._session.request_stop()  # Stop accepts only, not a writer-stop fact.


@contextmanager
def open_native_user_service_console(*, unit_observation_sha256, service_review_sha256,
        original_setup_bytes, expected_sha256, asset_root, serving_boundary,
        host_id, selection, deployment, worker, port=18743, checker_dependencies=None):
    """Actual product entry INSIDE the fixed manager-owned user service.

    Original installation and worker must already exist. This entry only
    composes the existing native console/Store and explicit v2 launcher. Manager
    startup, raw systemctl observation and independently reviewed serving/native
    boundaries remain trusted inputs, not generated approvals. No automatic
    grant, launch, capture, checker or controlled submission happens on open.
    """
    domain.require(serving_boundary is not None and callable(getattr(serving_boundary,'__enter__',None))
        and callable(getattr(serving_boundary,'__exit__',None)))
    domain.require(type(deployment) is dict and set(deployment)=={'operation_id','review_sha256','wrapper_sha256'})
    domain.require(worker is not None and type(port) is int and port==18743)
    with _boundary_lifetime(serving_boundary):
        service=prepare_supervisor(unit_observation_sha256=unit_observation_sha256,
                                   service_review_sha256=service_review_sha256)
        launcher=UbuntuNativeLauncher.from_user_service_deployment(project_root=domain.BASE/'project',
            host_id=host_id,selection=selection,deployment=dict(deployment,
                parent_identity=service['unit_identity'],service=service))
        # Outer boundary is already held across layout + app + HTTP lifetime;
        # nullcontext only avoids entering that dependency a second time.
        extra={} if checker_dependencies is None else {'checker_dependencies':checker_dependencies}
        with open_native_console(original_setup_bytes=original_setup_bytes,expected_sha256=expected_sha256,
                asset_root=asset_root,serving_boundary=nullcontext(),port=port,launcher=launcher,worker=worker,**extra) as session:
            scoped=UserServiceSession(session,service)
            try:yield scoped
            finally:scoped._closed=True
    # Original layout files are retained. Never remove/kill a shared parent or
    # assert that listener close implies service/candidate domain termination.
