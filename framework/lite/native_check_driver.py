"""Finite trusted capture/checker composition for the original native task.

No new scheduler, daemon, provider, grant or browser configuration. An explicit
collect request is persisted in the original Bootstrap provenance. The existing
service's bounded tick advances it; GET only projects facts. A missing/unknown
attempt is never relaunched, including after restart. The concrete fixed caller
still requires independent exact runtime admission; types and hashes do not
supply it. Six smoke results are not engineering acceptance or a writer fence.
"""
import copy
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import time

from framework.quality import expense_checker_launcher as launcher
from framework.quality import expense_checker_single as single
from framework.quality import expense_checker as checker
from framework.lite.native_capture import NativeCaptureBridge
from framework.lite.native_check_result import NativeCheckResultReader
from framework.local.storage import fingerprint
from framework.local.store import find, now
from framework.core.protocol import timestamp

LAUNCHER_SHA='41e7f659e0b9c1796b065c05b9036f7468a29914b6b831fdab1cf7b603fae409'
CHECKER_SHA='ddcdc61981200a743cc10f7648bf0c5389fe61a8d3e139aadd4499281c976c25'
# Final source pins are frozen after this SOURCE revision; v1 pins above retain
# their original meaning. No v1 result is relabelled as single-level evidence.
V2_LAUNCHER_SHA='57eb1d5fd13bf4fe70e6b986d328f27f6c2b6e99bd15b38f1e657be3dc88a0a5'
SINGLE_SHA='dcfc53fdb91491e246f043d128dd87574433ef71fb1fdb3b9e50e9e92b0998ed'
V3_LAUNCHER_SHA='4a89f5dd4a8e1ad1a8139c35d583d031cc62d17777304488cea094e560b919ed'
V3_SINGLE_SHA='2a950ff179cd77afc31443b4416af92cd00b3da9144d83803d35591a7ca2941f'
CALLER_INTENT=launcher.ROOT/'caller-intent.json'
CALLER_RESULT=launcher.ROOT/'caller-result.json'
CALLER_STREAMS={name:launcher.ROOT/('caller-'+name) for name in ('stdout','stderr')}


def require(value):
    if not value:raise ValueError('original native checker composition unresolved')


def digest(raw):return hashlib.sha256(raw).hexdigest()


def validate(value):
    require(type(value) is dict and set(value)=={'format','spec','attempt','launch','result','failure'}
        and value['format']=='native-check-driver/1' and type(value['spec']) is dict)
    spec=value['spec']
    require(set(spec)=={'caller_spec','caller_binding','capture_binding','recovery_factory_spec','recovery_factory_binding','worker'}
        and fingerprint(spec['caller_spec'])==spec['caller_binding']
        and type(spec['capture_binding']) is str and launcher.HASH.fullmatch(spec['capture_binding'])
        and type(spec['recovery_factory_spec']) is dict
        and fingerprint(spec['recovery_factory_spec'])==spec['recovery_factory_binding']
        and type(spec['worker']) is dict and set(spec['worker'])=={'worker_id','session_id','actor','lease_seconds'}
        and all(type(spec['worker'][k]) is str and spec['worker'][k] for k in ('worker_id','session_id','actor'))
        and type(spec['worker']['lease_seconds']) is int and 1<=spec['worker']['lease_seconds']<=3600)
    if value['attempt'] is not None:
        require(type(value['attempt']) is dict and set(value['attempt'])=={'operation_id','state'}
            and type(value['attempt']['operation_id']) is str and value['attempt']['state']=='attempted')
    for name in ('launch','result'):
        require(value[name] is None or (value['attempt'] is not None and type(value[name]) is dict))
    require(value['result'] is None or value['launch'] is not None)
    if value['launch'] is not None:validate_launch(value['launch'],spec['caller_spec'])
    if value['result'] is not None:
        require(set(value['result'])=={'result_sha256','caller_result_sha256'}
            and all(type(x) is str and launcher.HASH.fullmatch(x) for x in value['result'].values()))
    require(value['failure'] is None or (value['attempt'] is not None and type(value['failure']) is str
        and value['failure'] in ('capture_unknown','launch_unknown','checker_unknown','binding_unknown','closed')))


def transition(previous,current):
    if current is None:require(previous is None);return
    validate(current)
    if previous is None:
        require(all(current[k] is None for k in ('attempt','launch','result','failure')));return
    validate(previous);require(previous['spec']==current['spec'])
    for key in ('attempt','launch','result','failure'):
        if previous[key] is not None:require(previous[key]==current[key])
    changed=[k for k in ('attempt','launch','result','failure') if previous[k]!=current[k]]
    require(len(changed)<=1)
    if previous['failure'] is not None:require(not changed)


def validate_launch(request,spec):
    require(type(request) is dict and set(request)=={'caller_binding','config','config_sha256','source_expires_at'}
        and request['caller_binding']==fingerprint(spec) and type(request['config']) is dict
        and digest(launcher.canonical(request['config']))==request['config_sha256'])
    config=request['config']
    require(spec.get('format') in ('native-protected-checker-deployment/1','native-protected-checker-deployment/2','native-protected-checker-deployment/3'))
    version=spec['format'].rsplit('/',1)[1]
    fields={'format','operation_id','capture_relative_path','capture_request_sha256','capture_result_sha256',
        'capture_files_sha256','input_manifest_sha256','inputs_sha256','checker_sha256','launcher_sha256',
        'review_sha256','created_at','expires_at'}
    if version in ('2','3'):fields|={'single_sha256'}
    require(set(config)==fields and config['format']=='protected-expense-launch/'+version
        and type(config['operation_id']) is str and config['capture_relative_path']=='capture-'+digest(launcher.canonical(config['operation_id']))
        and config['launcher_sha256']==spec['launcher_sha256'] and config['checker_sha256']==spec['checker_sha256']
        and config['review_sha256']==spec['review_sha256']
        and type(config['inputs_sha256']) is dict and set(config['inputs_sha256'])==launcher.INPUTS)
    if version in ('2','3'):require(config['single_sha256']==spec['single_sha256'])
    for key,value in config.items():
        if key.endswith('_sha256') and key!='inputs_sha256':require(type(value) is str and launcher.HASH.fullmatch(value))
    require(all(type(v) is str and launcher.HASH.fullmatch(v) for v in config['inputs_sha256'].values()))
    require(launcher.timestamp(spec['created_at'])<=launcher.timestamp(config['created_at'])
        <launcher.timestamp(config['expires_at'])<=launcher.timestamp(spec['expires_at'])
        and launcher.timestamp(config['expires_at'])<=launcher.timestamp(request['source_expires_at'])
        and launcher.timestamp(config['expires_at'])-launcher.timestamp(config['created_at'])<=90)


def observed_single_cases(outer,request):
    """Re-read each original v2 domain; never substitute a summary for v1 PID1.

    This verifies protected recorder bytes. It is not a fresh kernel observation
    or a source-writer fence; exact deployment admission remains external.
    """
    config=request['config'];pin=request['config_sha256'];retained={}
    version=config['format'].rsplit('/',1)[1];require(version in ('2','3'))
    def read(path,limit=launcher.LIMIT):
        raw=launcher.read(path,limit);require(path not in retained or retained[path]==raw)
        retained[path]=raw;return raw
    require(type(outer) is dict and set(outer)=={'format','registration_sha256','operation_id','state',
        'controller_completed','input_hashes_unchanged','all_six_cases_stopped','case_domain_sha256',
        'checker_result_sha256','failure','cleanup_errors','engineering_accepted','source_stop_verified','execution_admitted'}
        and outer['format']=='protected-expense-observation/'+version and outer['registration_sha256']==pin
        and outer['operation_id']==config['operation_id'] and outer['state']=='process_observed'
        and outer['controller_completed'] is True and outer['input_hashes_unchanged'] is True
        and outer['all_six_cases_stopped'] is True and outer['failure'] is None and outer['cleanup_errors']==[]
        and all(outer[k] is False for k in ('engineering_accepted','source_stop_verified','execution_admitted'))
        and type(outer['case_domain_sha256']) is dict and set(outer['case_domain_sha256'])==set(checker.IDS))
    require(launcher.canonical(launcher.parsed(read(launcher.ROOT/'launch-result.json')))==launcher.canonical(outer))
    require(read(launcher.CONFIG)==launcher.canonical(config))
    require(launcher.parsed(read(launcher.ROOT/'launch-intent.json'))==dict(format='protected-expense-intent/'+version,
        registration_sha256=pin,registration=config,state='attempted'))
    raw=read(launcher.OUTPUT/'expense-check/result.json');report=launcher.parsed(raw)
    require(digest(raw)==outer['checker_result_sha256'] and type(report) is dict
        and report.get('format')=='expense-check-result/'+version and report.get('registration_sha256')==pin
        and report.get('manifest_sha256')==config['input_manifest_sha256'] and report.get('status')=='observed'
        and type(report.get('cases')) is list and len(report['cases'])==6
        and [row.get('case_id') for row in report['cases']]==list(checker.IDS))
    for row in report['cases']:
        name=row['case_id'];root=launcher.OUTPUT/'expense-check'/name
        domain_raw=read(root/'domain.json');domain=launcher.parsed(domain_raw)
        require(digest(domain_raw)==outer['case_domain_sha256'][name]==row['domain_sha256']
            and row['status'] in ('passed','failed') and launcher.parsed(read(root/'terminal.json'))==row)
        streams={n:read(root/('bwrap-status' if n=='status' else n),16384 if n=='status' else launcher.LIMIT)
                 for n in ('stdout','stderr','status')}
        single.validate_domain(domain,read(root/'namespace-observed.json'),read(root/'release-intent.json'),streams,
            pin=pin,operation_id=config['operation_id']+':'+name,case_id=name,release_frame=launcher.RELEASE,parse=launcher.parsed,expected_version=version,
            guardian_records={n:read(root/n,16384) for n in single.GUARD_FILES} if version=='3' else None,
            expires_at=config['expires_at'] if version=='3' else None)
        require(row['process']['exit_code']==launcher.parsed(streams['status'].splitlines()[1])['exit-code']
            and row['process']['eof'] is True and row['process']['reaped'] is True
            and row['process']['cleanup_errors']==[] and row['process']['stop_reason'] is None)
    for path,raw in retained.items():require(launcher.read(path,4*launcher.LIMIT)==raw)
    return outer['checker_result_sha256']


class ProtectedCheckerCaller:
    """Literal production launcher, finite original process, no general argv API.

    Deployment bytes are independently supplied before use. They pin the already
    installed launcher/checker/review and a finite outer window. A 90-second
    check registration is clipped to that original window; never a task grant.
    CAPTURES and OUTPUT must be preinstalled dedicated protected directories.
    """
    def __init__(self, *, original_deployment_bytes, expected_sha256):
        require(type(original_deployment_bytes) is bytes and digest(original_deployment_bytes)==expected_sha256)
        spec=launcher.parsed(original_deployment_bytes)
        require(type(spec) is dict and spec.get('format') in ('native-protected-checker-deployment/1','native-protected-checker-deployment/2','native-protected-checker-deployment/3'))
        fields={'format','launcher_sha256','checker_sha256','review_sha256','created_at','expires_at'}
        version=spec['format'].rsplit('/',1)[1]
        if version in ('2','3'):fields|={'single_sha256'}
        require(set(spec)==fields
            and spec['launcher_sha256']==(V3_LAUNCHER_SHA if version=='3' else V2_LAUNCHER_SHA if version=='2' else LAUNCHER_SHA) and spec['checker_sha256']==CHECKER_SHA
            and type(spec['review_sha256']) is str and launcher.HASH.fullmatch(spec['review_sha256'])
            and 0<launcher.timestamp(spec['expires_at'])-launcher.timestamp(spec['created_at'])<=900)
        if version in ('2','3'):require(spec['single_sha256']==(V3_SINGLE_SHA if version=='3' else SINGLE_SHA))
        self.spec=copy.deepcopy(spec);self.binding=fingerprint(spec);self._pid=os.getpid()
        self._process=None;self._pidfd=None;self._request=None;self._streams={k:bytearray() for k in CALLER_STREAMS}
        self._eof=set();self._seen={k:0 for k in CALLER_STREAMS};self._truncated=[]
        self._unknown=False;self._stop_at=None;self._closed=False

    def _alive(self):require(os.getpid()==self._pid and not self._closed and fingerprint(self.spec)==self.binding)

    def _fixed(self):
        self._alive()
        for path in (launcher.ROOT,launcher.CONTROL,launcher.CAPTURES,launcher.OUTPUT):launcher.directory(path,True)
        for path,pin in ((launcher.LAUNCHER,self.spec['launcher_sha256']),(launcher.CHECKER,CHECKER_SHA),
                (launcher.REVIEW,self.spec['review_sha256']),(launcher.PYTHON,launcher.PYTHON_SHA),(launcher.BWRAP,launcher.BWRAP_SHA)):
            require(digest(launcher.read(path,32*launcher.LIMIT))==pin)
        if self.spec['format'] in ('native-protected-checker-deployment/2','native-protected-checker-deployment/3'):
            require(digest(launcher.read(launcher.SINGLE))==self.spec['single_sha256'])

    def request(self, *, bridge, capture_request, capture_result, source_expires_at):
        self._fixed()
        require(type(bridge) is NativeCaptureBridge and bridge.export_root==launcher.CAPTURES
            and bridge.spec['checker_domain_review_sha256']==self.spec['review_sha256'])
        bridge.replay(request=capture_request,result=capture_result)
        created=int(time.time());end=min(created+90,int(launcher.timestamp(self.spec['expires_at'])),int(launcher.timestamp(source_expires_at)))
        require(launcher.timestamp(self.spec['created_at'])<=created<end)
        root=bridge.export_root/capture_result['relative_path']
        stamp=lambda value:datetime.fromtimestamp(value,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        version=self.spec['format'].rsplit('/',1)[1]
        config=dict(format='protected-expense-launch/'+version,operation_id=capture_request['operation_id'],
            capture_relative_path=capture_result['relative_path'],
            capture_request_sha256=digest(launcher.read(root/'intent.json')),
            capture_result_sha256=digest(launcher.read(root/'result.json')),
            capture_files_sha256=digest(launcher.read(root/'files.json',4*launcher.LIMIT)),
            input_manifest_sha256=capture_result['input_manifest_sha256'],
            inputs_sha256={name:digest(launcher.read(root/'inputs'/name)) for name in sorted(launcher.INPUTS)},
            checker_sha256=CHECKER_SHA,launcher_sha256=self.spec['launcher_sha256'],review_sha256=self.spec['review_sha256'],
            created_at=stamp(created),expires_at=stamp(end))
        if version in ('2','3'):config['single_sha256']=self.spec['single_sha256']
        return dict(caller_binding=self.binding,config=config,config_sha256=digest(launcher.canonical(config)),source_expires_at=source_expires_at)

    def start(self, request):
        """Original Bootstrap has durably stored this exact request already."""
        self._fixed();require(self._process is None and self._request is None);validate_launch(request,self.spec)
        require(type(request) is dict and set(request)=={'caller_binding','config','config_sha256','source_expires_at'}
            and request['caller_binding']==self.binding and digest(launcher.canonical(request['config']))==request['config_sha256'])
        config=request['config'];expiry=launcher.timestamp(config['expires_at'])
        require(time.time()<expiry<=min(launcher.timestamp(self.spec['expires_at']),launcher.timestamp(request['source_expires_at'])))
        require(not list(launcher.OUTPUT.iterdir()))
        # No recovery path turns any existing intent/config into permission to spawn.
        for path in (CALLER_INTENT,CALLER_RESULT,launcher.CONFIG,launcher.ROOT/'launch-intent.json',*CALLER_STREAMS.values()):
            require(not os.path.lexists(path))
        launcher.save(CALLER_INTENT,launcher.canonical(request))
        self._request=copy.deepcopy(request)
        launcher.save(launcher.CONFIG,launcher.canonical(config))
        launcher.load(request['config_sha256'])  # Exact original eight-input/binary validation, no execution.
        require(time.time()<expiry)
        self._deadline=time.monotonic()+min(90,expiry-time.time())
        self._process=subprocess.Popen([str(launcher.PYTHON),'-I','-B','-S',str(launcher.LAUNCHER),request['config_sha256']],
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd='/',
            env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},close_fds=True,start_new_session=True)
        self._pidfd=os.pidfd_open(self._process.pid,0)
        for name in self._streams:os.set_blocking(getattr(self._process,name).fileno(),False)

    def _drain(self):
        for name,buffer in self._streams.items():
            if name in self._eof:continue
            for _ in range(4):  # Bounded per service tick; no waiting for a pipe.
                try:data=os.read(getattr(self._process,name).fileno(),65536)
                except BlockingIOError:break
                if not data:self._eof.add(name);break
                self._seen[name]+=len(data);remaining=262144-len(buffer);buffer.extend(data[:remaining])
                if len(data)>remaining:self._truncated.append(name);self._unknown=True;break

    def _stop(self):
        if self._stop_at is None:
            self._unknown=True;self._stop_at=time.monotonic()
            if self._process.poll() is None:
                if self._pidfd is not None:signal.pidfd_send_signal(self._pidfd,signal.SIGTERM)
                else:self._process.terminate()  # Original Popen handle only.
        elif time.monotonic()>self._stop_at+10 and self._process.poll() is None:
            if self._pidfd is not None:signal.pidfd_send_signal(self._pidfd,signal.SIGKILL)
            else:self._process.kill()

    def _finish(self, code, errors):
        value=dict(format='native-protected-checker-process/1',request_sha256=digest(launcher.canonical(self._request)),
            process_exit_code=code,reaped=code is not None,eof=self._eof==set(self._streams),
            state='unknown',cleanup_errors=errors,streams={},result_sha256=None,engineering_accepted=False)
        for name,raw in self._streams.items():
            value['streams'][name]=dict(sha256=digest(raw),size=len(raw),observed_size=self._seen[name],truncated=name in self._truncated)
            try:launcher.save(CALLER_STREAMS[name],bytes(raw))
            except Exception as exc:errors.append(type(exc).__name__)
        try:
            if not self._unknown and code==0 and value['eof'] and not errors:
                outer=launcher.parsed(launcher.read(launcher.ROOT/'launch-result.json'))
                if self._request['config']['format'] in ('protected-expense-launch/2','protected-expense-launch/3'):
                    value['result_sha256']=observed_single_cases(outer,self._request)
                else:
                    require(outer['format']=='protected-expense-observation/1'
                        and outer['registration_sha256']==self._request['config_sha256'] and outer['state']=='process_observed'
                        and outer['operation_id']==self._request['config']['operation_id']
                        and outer['process_exit_code']==0 and outer['eof'] is True and outer['reaped'] is True
                        and outer['namespace_init_absent'] is True and outer['input_hashes_unchanged'] is True
                        and outer['cleanup_errors']==[] and outer['output_limit_exceeded'] is False)
                    value['result_sha256']=digest(launcher.read(launcher.OUTPUT/'expense-check/result.json'))
                    require(value['result_sha256']==outer['checker_result_sha256'])
                value['state']='observed'
        except Exception as exc:errors.append(type(exc).__name__)
        launcher.save(CALLER_RESULT,launcher.canonical(value))
        return value

    def poll(self,request):
        """Only observes the original process; never spawn or reconstruct a PID."""
        self._alive();validate_launch(request,self.spec);require(request==self._request or self._request is None)
        if CALLER_RESULT.exists():
            raw=launcher.read(CALLER_RESULT);value=launcher.parsed(raw)
            require(launcher.read(CALLER_INTENT)==launcher.canonical(request)
                and value['request_sha256']==digest(launcher.canonical(request)))
            require(set(value)=={'format','request_sha256','process_exit_code','reaped','eof','state','cleanup_errors','streams','result_sha256','engineering_accepted'}
                and value['format']=='native-protected-checker-process/1' and value['engineering_accepted'] is False)
            if value['state']=='observed':
                require(type(value['process_exit_code']) is int and value['process_exit_code']==0
                    and value['reaped'] is True and value['eof'] is True and value['cleanup_errors']==[]
                    and set(value['streams'])==set(CALLER_STREAMS))
                for name,path in CALLER_STREAMS.items():
                    data=launcher.read(path,262144);row=value['streams'][name]
                    require(row==dict(sha256=digest(data),size=len(data),observed_size=len(data),truncated=False))
                require(launcher.read(launcher.CONFIG)==launcher.canonical(request['config']))
                require(value['result_sha256']==digest(launcher.read(launcher.OUTPUT/'expense-check/result.json')))
                outer=launcher.parsed(launcher.read(launcher.ROOT/'launch-result.json'))
                if request['config']['format'] in ('protected-expense-launch/2','protected-expense-launch/3'):
                    require(observed_single_cases(outer,request)==value['result_sha256'])
                else:
                    require(outer['format']=='protected-expense-observation/1'
                        and outer['registration_sha256']==request['config_sha256'] and outer['state']=='process_observed'
                        and outer['checker_result_sha256']==value['result_sha256'] and outer['namespace_init_absent'] is True
                        and outer['eof'] is True and outer['reaped'] is True and outer['cleanup_errors']==[])
            else:require(value['state']=='unknown')
            return value
        require(self._process is not None and self._request==request)  # Restart with incomplete original = unknown.
        errors=[]
        try:
            self._drain()
            code=self._process.poll()
            if code is None and (self._unknown or time.monotonic()>=self._deadline or time.time()>=launcher.timestamp(request['config']['expires_at'])):self._stop()
            if code is None:return None
            if self._eof!=set(self._streams):
                if self._stop_at is None:self._stop_at=time.monotonic()
                if time.monotonic()<self._stop_at+10:return None
                self._unknown=True
        except Exception as exc:
            errors.append(type(exc).__name__);self._unknown=True
            try:self._stop()
            except Exception as cleanup:errors.append(type(cleanup).__name__)
            code=self._process.poll()
            if code is None:raise ValueError('owned checker process unresolved') from exc
        for name in self._streams:
            try:getattr(self._process,name).close()
            except Exception as exc:errors.append(type(exc).__name__)
        if self._pidfd is not None:
            try:os.close(self._pidfd)
            except Exception as exc:errors.append(type(exc).__name__)
            self._pidfd=None
        return self._finish(code,errors)

    def close(self):
        """Bounded original-handle cleanup; all raw prefixes survive OS errors."""
        if os.getpid()!=self._pid or self._closed:return
        errors=[];code=None
        try:
            if self._process is None or CALLER_RESULT.exists():return
            self._unknown=True
            try:self._drain()
            except Exception as exc:errors.append('drain:'+type(exc).__name__)
            try:self._stop()
            except Exception as exc:errors.append('terminate:'+type(exc).__name__)
            end=time.monotonic()+10
            try:code=self._process.wait(timeout=max(.01,end-time.monotonic()))
            except Exception as exc:
                errors.append('wait:'+type(exc).__name__)
                try:
                    if self._pidfd is not None:signal.pidfd_send_signal(self._pidfd,signal.SIGKILL)
                    else:self._process.kill()
                except Exception as kill:errors.append('kill:'+type(kill).__name__)
                try:code=self._process.wait(timeout=1)
                except Exception as wait:errors.append('reap:'+type(wait).__name__)
        finally:
            if self._process is not None and not CALLER_RESULT.exists():
                try:self._drain()
                except Exception as exc:errors.append('final-drain:'+type(exc).__name__)
                for name in self._streams:
                    try:getattr(self._process,name).close()
                    except Exception as exc:errors.append('close-'+name+':'+type(exc).__name__)
                if self._pidfd is not None:
                    try:os.close(self._pidfd)
                    except Exception as exc:errors.append('close-pidfd:'+type(exc).__name__)
                    self._pidfd=None
                try:self._finish(code,errors)
                finally:self._closed=True
            else:self._closed=True


class NativeCheckDriver:
    def __init__(self, owner, *, caller, recovery_factory, worker_id, session_id, actor, lease_seconds=600):
        from framework.adapters.native_service_recovery import NativeServiceRecoveryFactory
        require(not owner._blocked and type(caller) is ProtectedCheckerCaller and type(recovery_factory) is NativeServiceRecoveryFactory
            and type(owner.capture_bridge) is NativeCaptureBridge and owner.inputs is not None)
        self.owner=owner;self.caller=caller;self.recovery_factory=recovery_factory
        require(caller.spec['review_sha256']==owner.capture_bridge.spec['checker_domain_review_sha256']
            and owner.capture_bridge.export_root==launcher.CAPTURES
            and all(owner.inputs['config'][k]==v for k,v in dict(worker_id=worker_id,session_id=session_id,actor=actor).items()))
        self.spec=dict(caller_spec=copy.deepcopy(caller.spec),caller_binding=caller.binding,capture_binding=owner.capture_bridge.binding,
            recovery_factory_spec=copy.deepcopy(recovery_factory.spec),recovery_factory_binding=recovery_factory.binding,worker=dict(worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds))
        self.failed=False
        value=dict(format='native-check-driver/1',spec=self.spec,attempt=None,launch=None,result=None,failure=None);validate(value)
        current=owner.inputs.get('checker')
        if current is None:
            require(owner.inputs.get('completion') is None)
            new=copy.deepcopy(owner.inputs);new.update(format='console-native-execution/3',completion=None,checker=value);owner._save(new)
        else:validate(current);require(current['spec']==self.spec)

    @property
    def value(self):return self.owner.inputs['checker']

    def _save(self,key,value):
        current=copy.deepcopy(self.value);current[key]=copy.deepcopy(value);transition(self.value,current)
        original=copy.deepcopy(self.owner.inputs);original['checker']=current
        try:self.owner._save(original)
        except BaseException:self.failed=True;raise

    def _ready(self):
        require(not self.failed and not self.owner._blocked and self.value['failure'] is None)
        require(self.caller.spec==self.spec['caller_spec'] and self.caller.binding==fingerprint(self.caller.spec)
            and self.recovery_factory.spec==self.spec['recovery_factory_spec']
            and self.recovery_factory.binding==fingerprint(self.recovery_factory.spec)
            and self.owner.capture_bridge.binding==self.spec['capture_binding'])
        state=self.owner.store.inspect();require(not state['consistency_errors'])
        snapshot=state['state']['snapshot'];project=snapshot['project']
        wp=find(snapshot['work_packages'],self.owner.inputs['wp_id']);grant=find(snapshot['authorizations'],wp['authorization_ref'])
        require(not project['paused'] and project['budget']=='available' and grant['state']=='granted'
            and timestamp(now())<timestamp(grant['expires_at']))
        require(len(self.owner.inputs['operations'])==3 and all(x['observed'] for x in self.owner.inputs['operations']))
        _,record=self.owner._record(state['state'])
        require(record['state']=='exited' and type(record['exit_code']) is int and record['exit_code']==0)
        flow=self.owner._flow_inputs()
        require(state['state']['store_id']==flow['binding']['store_id']
            and self.owner.inputs['registration_sha256']==fingerprint(flow['registration'])
            and self.owner.inputs['authorization_sha256']==fingerprint(flow['authorization']))
        original=flow['authorization']['payload']
        require(grant['issuer']==flow['binding']['actor'] and grant['decision_ref']==original['decision_ref']
            and grant['expires_at']==original['expires_at'] and grant['wp_refs']==[wp['id']])
        deadlines=[grant['expires_at'],self.caller.spec['expires_at']]
        deployment=self.owner.launcher.cgroup_deployment
        if deployment is not None and deployment.get('service') is not None:
            from framework.adapters import native_cgroup
            native_cgroup.service_live(deployment['service'])
            deadlines.append(deployment['service']['expires_at'])
        expiry=min(deadlines,key=timestamp)
        require(timestamp(now())<timestamp(expiry) and time.time()<launcher.timestamp(expiry))
        return record,expiry

    def request(self):
        self._ready();require(self.value['attempt'] is None)
        self._save('attempt',dict(operation_id=self.owner._id('check-driver'),state='attempted'))

    def tick(self):
        """Only the admitted service loop calls this; HTTP GET never does."""
        if self.value['attempt'] is None or self.value['failure'] is not None or self.owner.completion is not None:return
        require(not self.failed and not self.owner._blocked)
        stage='capture_unknown'
        try:
            request=self.value['launch']
            if request is None:
                _,expiry=self._ready()
                captured=self.owner.capture_inputs(dict(handle=self.owner.inputs['handle'],confirm=True))
                observation=self.owner.inputs['observation'];stage='launch_unknown'
                request=self.caller.request(bridge=self.owner.capture_bridge,capture_request=observation['attempt'],capture_result=captured,source_expires_at=expiry)
                self._save('launch',request)  # BEFORE config, caller intent or Popen.
                _,latest_expiry=self._ready();require(timestamp(latest_expiry)>=timestamp(request['config']['expires_at']))
                self.caller.start(request)
                return
            stage='checker_unknown';result=self.caller.poll(request)
            if result is None:return
            require(result['state']=='observed' and result['result_sha256'] is not None)
            summary=dict(result_sha256=result['result_sha256'],caller_result_sha256=digest(launcher.read(CALLER_RESULT)))
            if self.value['result'] is None:self._save('result',summary)
            else:require(self.value['result']==summary)
            stage='binding_unknown'
            reader=NativeCheckResultReader(capture_bridge=self.owner.capture_bridge,output_root=launcher.OUTPUT/'expense-check')
            observation=self.owner.inputs['observation']
            require(self.owner.executor is not None and fingerprint(self.recovery_factory.spec)==self.spec['recovery_factory_binding'])
            observer=self.recovery_factory.for_capture(executor=self.owner.executor,capture_bridge=self.owner.capture_bridge,
                capture_request=observation['attempt'],capture_result=observation['result'])
            parameters=dict(reader=reader,expected_result_sha256=summary['result_sha256'],
                recovery_review_sha256=self.recovery_factory.spec['review_sha256'],**self.spec['worker'])
            if self.owner.inputs.get('completion') is None:
                self.owner.configure_completion_observer(observer=observer,**parameters)
            else:
                # Reconstruct only the SAME persisted completion dependency.
                # Its constructor compares the immutable original spec; status
                # replays receipts without requiring a fresh execution grant.
                # Every subsequent new write retains NativeCompletion's guard.
                from framework.adapters.reconciliation import RecoveryController
                self.owner.configure_completion(recovery=RecoveryController(self.owner.executor,observer=observer),**parameters)
        except Exception:
            try:self.caller.close()
            except Exception:pass  # Original raw/intent remains unknown; never enable a retry.
            if not self.failed and not self.owner._blocked and self.value['failure'] is None:self._save('failure',stage)
            raise

    def status(self):
        require(not self.failed and not self.owner._blocked);validate(self.value)
        if self.value['failure'] is not None:return 'blocked'
        if self.value['attempt'] is not None:return 'checking'
        try:self._ready();return 'check_ready'
        except (ValueError,KeyError,OSError,TypeError):return None

    def close(self):
        try:self.caller.close()
        finally:
            if self.value['attempt'] is not None and self.value['result'] is None and self.value['failure'] is None and not self.owner._blocked:
                self._save('failure','closed')
