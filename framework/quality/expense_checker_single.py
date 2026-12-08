"""V2 fixed single-level expense checker, trusted SOURCE pending admission.

The fixed launcher loads these independently pinned stdlib bytes on Ubuntu.
Only the six fixed case children execute the captured artifact, each behind the
original exact-frame/EOF gate in its own PID1 namespace. The trusted checker
is outside those namespaces; no candidate module is imported here. Its source,
original capture, oracle and records are never mounted into a case. This is not
a generic executor, permission grant, retry path or all-writer fence.

The v1 nested launcher remains a distinct historical version. In v2 each case
has its own original PID/start time/namespace/pidfd and stop observation. Actual
parent-death and descriptor/isolation canaries are still required; source or a
mock observation does not establish those OS properties.
"""
import json
import hashlib
import os
from pathlib import Path
import selectors
import select
import resource
import signal
import subprocess
import time


def require(value):
    if not value:raise ValueError('original single-level checker boundary unresolved')


# V3 is an explicit successor. These fixed helpers never execute a command or
# accept a callback supplied by a subject. Their only signal target is the
# original namespace-init pidfd acquired before the fork.
GUARD_READY=b'V4-GUARDIAN-READY\n'
GUARD_FILES=('guardian-intent.json','guardian-fork.json','guardian-ready.json','guardian-observed.json','guardian-result.json')


def _proc_identity(pid):
    require(type(pid) is int and pid>1)
    fd=os.open('/proc/'+str(pid)+'/stat',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:raw=os.read(fd,4097)
    finally:os.close(fd)
    require(len(raw)<=4096)
    fields=raw.rsplit(b')',1)[1].split()
    ns=os.stat('/proc/'+str(pid)+'/ns/pid')
    return dict(pid=pid,start_ticks=int(fields[19]),pid_namespace=dict(device=ns.st_dev,inode=ns.st_ino))


def _pidfd_exited(fd):
    poll=select.poll();poll.register(fd,select.POLLIN)
    events=poll.poll(0)
    require(all(observed==fd and flags & select.POLLIN and not flags & ~(select.POLLIN|select.POLLHUP) for observed,flags in events))
    return bool(events)


def _guardian_decision(parent_exit,init_exit,monotonic_expired,wall_expired):
    # An exited init needs no further signal. Parent death otherwise takes
    # precedence over timeout; none of these observations implies completion.
    if init_exit:return 'init_exit'
    if parent_exit:return 'parent_exit'
    if monotonic_expired or wall_expired:return 'deadline'
    return None


def _close_except(keep):
    require(all(type(fd) is int and fd>=0 for fd in keep) and len(set(keep))==len(keep))
    # Linux close_range-backed closerange also closes 0/1/2. No gate, stream,
    # Store/config or model descriptor survives into the fixed guardian.
    limit=resource.getrlimit(resource.RLIMIT_NOFILE)[1]
    require(type(limit) is int and 0<limit<=1048576)
    start=0
    for fd in sorted(keep):
        require(fd<limit);os.closerange(start,fd);start=fd+1
    os.closerange(start,limit)


def _guardian_save(rootfd,name,raw):
    require(name in ('guardian-ready.json','guardian-result.json') and len(raw)<=16384)
    fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=rootfd)
    try:
        offset=0
        while offset<len(raw):
            written=os.write(fd,raw[offset:]);require(written>0);offset+=written
        os.fsync(fd)
    finally:os.close(fd)
    os.fsync(rootfd)


def _guardian_child(parentfd,initfd,rootfd,readyfd,intent,launch):
    # The exclusive conditional stop intent was fsynced BEFORE fork. Once a
    # death/expiry is observed, no diagnostic write/fsync precedes SIGKILL.
    code=2;ready_raw=None;reason='guardian_error';signal_attempted=False
    signal_returned=False;init_exit=False;failure=None;signal_started_ns=None
    try:
        _close_except((parentfd,initfd,rootfd,readyfd))
        own=_proc_identity(os.getpid())
        require(own['pid_namespace']==intent['parent']['pid_namespace'])
        ready_raw=launch.canonical(dict(format='expense-guardian-ready/1',
            intent_sha256=launch.sha(launch.canonical(intent)),guardian=own))
        _guardian_save(rootfd,'guardian-ready.json',ready_raw)
        # Saving readiness can consume the old window or overlap parent death.
        # Recheck before ACK; a missing ACK can never release the case.
        require(not _pidfd_exited(parentfd) and not _pidfd_exited(initfd)
            and time.monotonic()<intent['deadline_monotonic_ns']/1e9
            and time.time()<launch.timestamp(intent['expires_at']))
        require(os.write(readyfd,GUARD_READY)==len(GUARD_READY));os.close(readyfd);readyfd=None
        poll=select.poll();poll.register(parentfd,select.POLLIN);poll.register(initfd,select.POLLIN)
        while True:
            init_exit=_pidfd_exited(initfd)
            reason=_guardian_decision(_pidfd_exited(parentfd),init_exit,
                time.monotonic()>=intent['deadline_monotonic_ns']/1e9,
                time.time()>=launch.timestamp(intent['expires_at']))
            if reason:break
            # One absolute end, never a refreshed timeout per iteration.
            remaining=min(intent['deadline_monotonic_ns']/1e9-time.monotonic(),
                launch.timestamp(intent['expires_at'])-time.time())
            poll.poll(max(0,min(20,int(remaining*1000))))
        if reason!='init_exit':
            signal_attempted=True;signal_started_ns=time.monotonic_ns()
            signal.pidfd_send_signal(initfd,signal.SIGKILL);signal_returned=True
        cleanup_end=intent['deadline_monotonic_ns']/1e9+3
        while not init_exit and time.monotonic()<cleanup_end:
            init_exit=_pidfd_exited(initfd)
            if not init_exit:poll.poll(10)
        require(init_exit)
        if reason=='init_exit':code=0
    except BaseException as exc:
        failure=type(exc).__name__
        # Even a readiness/persistence failure first kills the original init.
        # This is emergency cleanup, never a passing guardian receipt.
        try:
            if not signal_attempted and not _pidfd_exited(initfd):
                signal_attempted=True;signal_started_ns=time.monotonic_ns()
                signal.pidfd_send_signal(initfd,signal.SIGKILL);signal_returned=True
            init_exit=_pidfd_exited(initfd)
        except BaseException as cleanup:failure+=':'+type(cleanup).__name__
    finally:
        result=dict(format='expense-guardian-result/1',intent_sha256=launch.sha(launch.canonical(intent)),
            ready_sha256=launch.sha(ready_raw) if ready_raw is not None else None,
            reason=reason,signal_attempted=signal_attempted,signal_returned=signal_returned,
            signal_started_monotonic_ns=signal_started_ns,init_pidfd_exit_observed=init_exit,
            failure=failure,exit_code=code,finished_monotonic_ns=time.monotonic_ns())
        try:_guardian_save(rootfd,'guardian-result.json',launch.canonical(result))
        except BaseException:code=2
        for fd in (parentfd,initfd,rootfd,readyfd):
            if fd is not None:
                try:os.close(fd)
                except BaseException:code=2
        os._exit(code)


def _guardian_start(root,child,initfd,domain,end,expiry,launch):
    parent=_proc_identity(os.getpid());parentfd=rootfd=r=w=None;pid=None;pidfd=None
    intent=dict(format='expense-guardian-intent/1',registration_sha256=domain['registration_sha256'],
        operation_id=domain['operation_id'],case_id=domain['case_id'],parent=parent,child=child,
        deadline_monotonic_ns=int(end*1e9),created_monotonic_ns=time.monotonic_ns(),expires_at=expiry,
        conditional_stop=['parent_exit','deadline','guardian_error'],signal='SIGKILL',target='original_init_pidfd')
    domain['guardian']={'state':'attempted','pid':None,'identity':None,'setup_errors':[]}
    launch.save(root/'guardian-intent.json',launch.canonical(intent))
    try:
        require(not launch.STOP and time.monotonic()<end and time.time()<launch.timestamp(expiry))
        parentfd=os.pidfd_open(parent['pid']);rootfd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        r,w=os.pipe2(os.O_CLOEXEC)
        require(len(os.listdir('/proc/self/task'))==1)
        pid=os.fork()
        if pid==0:_guardian_child(parentfd,initfd,rootfd,w,intent,launch)
        # The child must never fall back into the launcher's code.
        require(pid>1)
        domain['guardian']['pid']=pid
        launch.save(root/'guardian-fork.json',launch.canonical(dict(format='expense-guardian-fork/1',
            pid=pid,parent=parent,intent_sha256=launch.sha(launch.canonical(intent)))))
        fd=w;w=None;os.close(fd)
        fd=parentfd;parentfd=None;os.close(fd)
        fd=rootfd;rootfd=None;os.close(fd)
        pidfd=os.pidfd_open(pid);own=_proc_identity(pid);domain['guardian']['identity']=own
        require(own['pid_namespace']==parent['pid_namespace'] and own['pid_namespace']!=child['pid_namespace'])
        expected_ready=launch.canonical(dict(format='expense-guardian-ready/1',
            intent_sha256=launch.sha(launch.canonical(intent)),guardian=own))
        observed=dict(format='expense-guardian-observed/1',guardian=own,parent=parent,child=child,
            intent_sha256=launch.sha(launch.canonical(intent)),ready_sha256=launch.sha(expected_ready))
        # Original PID/start and expected ready bytes survive a missing ACK.
        launch.save(root/'guardian-observed.json',launch.canonical(observed))
        os.set_blocking(r,False);ack=bytearray();eof=False
        while not eof:
            require(not launch.STOP and time.monotonic()<end and time.time()<launch.timestamp(expiry)
                and not _pidfd_exited(pidfd))
            if not select.select([r],[],[],min(.02,max(0,end-time.monotonic())))[0]:continue
            data=os.read(r,len(GUARD_READY)+1-len(ack))
            if not data:eof=True
            else:ack.extend(data);require(len(ack)<=len(GUARD_READY))
        require(bytes(ack)==GUARD_READY)
        ready_raw=launch.read(root/'guardian-ready.json',16384);ready=launch.parsed(ready_raw)
        require(ready==dict(format='expense-guardian-ready/1',intent_sha256=launch.sha(launch.canonical(intent)),guardian=own))
        require(ready_raw==expected_ready)
        require(not launch.STOP and not _pidfd_exited(pidfd)
            and time.monotonic()<end and time.time()<launch.timestamp(expiry))
        return dict(pid=pid,pidfd=pidfd,identity=own,reaped=False,exit_code=None,setup=domain['guardian'])
    except BaseException as original_error:
        # Failed setup never loses ownership or substitutes a cleanup exception
        # for the original error. Numeric PID is only used to wait for our own
        # child; signals always use retained original pidfds.
        errors=domain['guardian']['setup_errors']
        def failed(step,exc):errors.append(dict(step=step,error_type=type(exc).__name__))
        try:signal.pidfd_send_signal(initfd,signal.SIGKILL)
        except BaseException as exc:failed('stop-original-init',exc)
        if pid is not None and pid>1:
            try:
                stop_end=min(end+3,time.monotonic()+3)
                found=0
                while time.monotonic()<stop_end:
                    found,_=os.waitpid(pid,os.WNOHANG)
                    if found==pid:break
                    time.sleep(.01)
                if found!=pid:
                    if pidfd is not None:signal.pidfd_send_signal(pidfd,signal.SIGKILL)
                    found,_=os.waitpid(pid,os.WNOHANG)
                require(found==pid)
                domain['guardian']['setup_child_reaped']=True
            except BaseException as exc:failed('stop-reap-original-guardian',exc)
        if pidfd is not None:
            try:os.close(pidfd)
            except BaseException as exc:failed('close-guardian-pidfd',exc)
        domain['guardian']['setup_failure']=type(original_error).__name__
        raise
    finally:
        for label,fd in (('parent-pidfd',parentfd),('root',rootfd),('ready-read',r),('ready-write',w)):
            if fd is not None:
                try:os.close(fd)
                except BaseException as exc:
                    domain['guardian']['setup_errors'].append(dict(step='close-'+label,error_type=type(exc).__name__))
        # The caller checks setup_errors before release. Cleanup errors cannot
        # erase the original exception or prevent the remaining closes.


def _guardian_finish(handle,root,end,launch):
    require(handle is not None)
    while time.monotonic()<end:
        pid,status=os.waitpid(handle['pid'],os.WNOHANG)
        if pid==handle['pid']:
            handle['reaped']=True;handle['exit_code']=os.waitstatus_to_exitcode(status);break
        time.sleep(.01)
    require(handle['reaped'] and handle['exit_code']==0)
    raw={name:launch.read(root/name,16384) for name in GUARD_FILES}
    result=launch.parsed(raw['guardian-result.json'])
    require(result['reason']=='init_exit' and result['failure'] is None
        and result['signal_attempted'] is False and result['signal_returned'] is False
        and result['init_pidfd_exit_observed'] is True and result['exit_code']==0)
    return dict(files_sha256={name:launch.sha(data) for name,data in raw.items()},
        guardian=handle['identity'],reaped=True,exit_code=0)


def validate_guardian(binding,records,child,*,pin,operation_id,case_id,expires_at,parse):
    sha=lambda raw:hashlib.sha256(raw).hexdigest()
    same=lambda a,b:json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False)
    require(type(binding) is dict and set(binding)=={'files_sha256','guardian','reaped','exit_code'}
        and binding['reaped'] is True and type(binding['exit_code']) is int and binding['exit_code']==0
        and type(records) is dict and set(records)==set(GUARD_FILES)
        and binding['files_sha256']=={name:sha(raw) for name,raw in records.items()})
    intent,fork,ready,observed,result=(parse(records[name]) for name in GUARD_FILES)
    require(type(intent) is dict and set(intent)=={'format','registration_sha256','operation_id','case_id','parent','child',
        'deadline_monotonic_ns','created_monotonic_ns','expires_at','conditional_stop','signal','target'}
        and intent['format']=='expense-guardian-intent/1' and intent['registration_sha256']==pin
        and intent['operation_id']==operation_id and intent['case_id']==case_id and same(intent['child'],child)
        and intent['expires_at']==expires_at
        and intent['conditional_stop']==['parent_exit','deadline','guardian_error'] and intent['signal']=='SIGKILL'
        and intent['target']=='original_init_pidfd' and type(intent['deadline_monotonic_ns']) is int
        and type(intent['created_monotonic_ns']) is int and 0<intent['created_monotonic_ns']<intent['deadline_monotonic_ns']
        and intent['deadline_monotonic_ns']-intent['created_monotonic_ns']<=10000000000)
    for identity in (intent['parent'],binding['guardian']):
        require(type(identity) is dict and set(identity)=={'pid','start_ticks','pid_namespace'}
            and all(type(identity[k]) is int and identity[k]>1 for k in ('pid','start_ticks'))
            and type(identity['pid_namespace']) is dict and set(identity['pid_namespace'])=={'device','inode'}
            and all(type(n) is int and n>0 for n in identity['pid_namespace'].values()))
    require(binding['guardian']['pid'] not in (intent['parent']['pid'],child['pid'])
        and binding['guardian']['pid_namespace']==intent['parent']['pid_namespace']
        and binding['guardian']['pid_namespace']!=child['pid_namespace'])
    require(same(fork,dict(format='expense-guardian-fork/1',pid=binding['guardian']['pid'],parent=intent['parent'],intent_sha256=sha(records['guardian-intent.json']))))
    require(same(ready,dict(format='expense-guardian-ready/1',intent_sha256=sha(records['guardian-intent.json']),guardian=binding['guardian']))
        and same(observed,dict(format='expense-guardian-observed/1',guardian=binding['guardian'],parent=intent['parent'],child=child,
            intent_sha256=sha(records['guardian-intent.json']),ready_sha256=sha(records['guardian-ready.json']))))
    require(type(result) is dict and set(result)=={'format','intent_sha256','ready_sha256','reason','signal_attempted',
        'signal_returned','signal_started_monotonic_ns','init_pidfd_exit_observed','failure','exit_code','finished_monotonic_ns'}
        and result['format']=='expense-guardian-result/1' and result['intent_sha256']==sha(records['guardian-intent.json'])
        and result['ready_sha256']==sha(records['guardian-ready.json']) and result['reason']=='init_exit'
        and result['signal_attempted'] is False and result['signal_returned'] is False
        and result['signal_started_monotonic_ns'] is None and result['init_pidfd_exit_observed'] is True
        and result['failure'] is None and type(result['exit_code']) is int and result['exit_code']==0
        and type(result['finished_monotonic_ns']) is int and intent['created_monotonic_ns']<=result['finished_monotonic_ns']<=intent['deadline_monotonic_ns']+3000000000)
    return binding


def validate_domain(domain,namespace_raw,release_raw,streams,*,pin,operation_id,case_id,release_frame,parse,expected_version='2',guardian_records=None,expires_at=None):
    """Read-only exact record validation, not a fresh OS stop observation."""
    sha=lambda raw:hashlib.sha256(raw).hexdigest()
    same=lambda left,right:json.dumps(left,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(right,sort_keys=True,separators=(',',':'),allow_nan=False)
    require(expected_version in ('2','3'))
    fields={'format','registration_sha256','operation_id','case_id',
        'child','release_attempted','namespace_init_absent','namespace_observation_sha256',
        'release_intent_sha256','streams','cleanup_errors','state','writer_stop_confirmed'}
    if expected_version=='3':fields|={'guardian'}
    require(type(domain) is dict and set(domain)==fields
        and domain['format']=='expense-case-domain/'+expected_version and domain['registration_sha256']==pin
        and domain['operation_id']==operation_id and domain['case_id']==case_id
        and domain['release_attempted'] is True and domain['namespace_init_absent'] is True
        and domain['state']=='stopped_observed' and domain['cleanup_errors']==[]
        and domain['writer_stop_confirmed'] is False)
    child=domain['child']
    require(type(child) is dict and set(child)=={'pid','start_ticks','pid_namespace','status_sha256','namespace_pid'}
        and type(child['pid']) is int and child['pid']>1 and type(child['start_ticks']) is int and child['start_ticks']>0
        and type(child['namespace_pid']) is int and child['namespace_pid']==1
        and type(child['status_sha256']) is str and len(child['status_sha256'])==64
        and all(c in '0123456789abcdef' for c in child['status_sha256'])
        and type(child['pid_namespace']) is dict and set(child['pid_namespace'])=={'device','inode'}
        and all(type(v) is int and v>0 for v in child['pid_namespace'].values()))
    guard_release={}
    if expected_version=='3':
        validate_guardian(domain['guardian'],guardian_records,child,pin=pin,operation_id=operation_id,
            case_id=case_id,expires_at=expires_at,parse=parse)
        guard_release=dict(guardian_ready_sha256=domain['guardian']['files_sha256']['guardian-ready.json'],
            guardian_observation_sha256=domain['guardian']['files_sha256']['guardian-observed.json'])
    else:require(guardian_records is None)
    require(sha(namespace_raw)==domain['namespace_observation_sha256'] and same(parse(namespace_raw),child)
        and sha(release_raw)==domain['release_intent_sha256']
        and same(parse(release_raw),dict(child=child,frame_sha256=sha(release_frame),operation_id=operation_id,registration_sha256=pin,**guard_release))
        and type(domain['streams']) is dict and set(domain['streams'])==set(streams)=={'stdout','stderr','status'})
    for name,raw in streams.items():
        row=domain['streams'][name]
        require(type(row) is dict and set(row)=={'sha256','size','observed_size','truncated'}
            and row['sha256']==sha(raw) and type(row['size']) is int and row['size']==len(raw)
            and type(row['observed_size']) is int and row['observed_size']==len(raw) and row['truncated'] is False)
    status=[parse(line) for line in streams['status'].splitlines()]
    require(len(status)==2 and type(status[0]) is dict and status[0].get('child-pid')==child['pid']
        and type(status[0].get('child-pid')) is int and type(status[1]) is dict
        and set(status[1])=={'exit-code'} and type(status[1]['exit-code']) is int and 0<=status[1]['exit-code']<126)
    return child


def command(inputs,case_root,gate_fd,status_fd,artifact_pin,input_pin,launcher_path,expires_at):
    """Only callers with the already validated fixed registration use this.

    Arguments are trusted internal original paths, not a browser/CLI path API.
    The consumer independently reconstructs this same literal command.
    """
    require(type(gate_fd) is int and type(status_fd) is int
        and 3<=gate_fd<=1048576 and 3<=status_fd<=1048576 and gate_fd!=status_fd)
    return ['/usr/bin/bwrap','--json-status-fd',str(status_fd),'--sync-fd',str(gate_fd),
        '--unshare-user','--unshare-pid','--unshare-net','--unshare-ipc','--unshare-uts',
        '--unshare-cgroup','--as-pid-1','--die-with-parent','--new-session','--cap-drop','ALL',
        '--clearenv','--setenv','PATH','/usr/bin','--setenv','HOME','/tmp','--setenv','LANG','C.UTF-8',
        '--dir','/usr','--dir','/usr/bin','--dir','/usr/lib',
        '--ro-bind','/usr/bin/python3.14','/usr/bin/python3.14',
        '--ro-bind','/usr/lib/python3.14','/usr/lib/python3.14',
        '--ro-bind','/usr/lib/x86_64-linux-gnu','/usr/lib/x86_64-linux-gnu',
        '--symlink','usr/lib','/lib','--symlink','usr/lib/x86_64-linux-gnu','/lib64',
        '--proc','/proc','--dev','/dev','--tmpfs','/tmp','--dir','/case','--dir','/control',
        '--ro-bind',str(launcher_path),'/control/checker-launcher.py',
        '--ro-bind',str(inputs/'subject/expense_summary.py'),'/case/expense_summary.py',
        '--ro-bind',str(case_root/'input.csv'),'/case/input.csv',
        '--bind',str(case_root/'work'),'/work','--chdir','/work','--',
        '/usr/bin/python3.14','-I','-B','-S','/control/checker-launcher.py','inside-case',
        str(gate_fd),artifact_pin,input_pin,expires_at]


def capture(root,config,pin,inputs,deadline,checker,launch):
    """One owned namespace; all effects have an original exclusive intent."""
    version=config['format'].rsplit('/',1)[1];require(version in ('2','3'))
    guarded=version=='3';guardian=None
    started=time.monotonic();end=min(deadline,started+10)
    expiry=launch.timestamp(config['expires_at'])
    streams={name:bytearray() for name in ('stdout','stderr','status')}
    seen={name:0 for name in streams};truncated=[]
    process=None;selector=None;gate_read=gate_write=status_read=status_write=owned=None
    obs=dict(exit_code=None,eof=False,reaped=False,stop_reason=None,
        whole_domain_stop='not_asserted',duration_seconds=None,attempted_at_ns=time.time_ns(),
        finished_at_ns=None,supervisor_pid=None,launch_attempted=False,
        output_limit_exceeded=False,timed_out=False,cleanup_errors=[])
    domain=dict(format='expense-case-domain/'+version,registration_sha256=pin,
        operation_id=config['operation_id']+':'+root.name,case_id=root.name,
        child=None,release_attempted=False,namespace_init_absent=False,
        namespace_observation_sha256=None,release_intent_sha256=None,
        streams={},cleanup_errors=[],state='unknown',writer_stop_confirmed=False)
    if guarded:domain['guardian']=None

    def active():
        require(not launch.STOP)
        if time.monotonic()>=end or time.time()>=expiry:raise TimeoutError('original case deadline')

    def error(step,exc):
        row=dict(step=step,error_type=type(exc).__name__,errno=getattr(exc,'errno',None))
        obs['cleanup_errors'].append(row);domain['cleanup_errors'].append(row)
        if obs['stop_reason'] is None:obs['stop_reason']='CleanupError'

    try:
        active()
        gate_read,gate_write=os.pipe2(os.O_CLOEXEC)
        status_read,status_write=os.pipe2(os.O_CLOEXEC)
        input_pin=launch.sha(launch.read(root/'input.csv'))
        argv=command(inputs,root,gate_read,status_write,
            config['inputs_sha256']['subject/expense_summary.py'],input_pin,launch.LAUNCHER,config['expires_at'])
        launch.save(root/'intent.json',launch.canonical(dict(format='expense-case-intent/'+version,
            operation_id=domain['operation_id'],registration_sha256=pin,
            argv=argv,input_sha256=input_pin,state='attempted')))
        active()
        obs['launch_attempted']=True
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            cwd='/',env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},close_fds=True,
            pass_fds=(gate_read,status_write),start_new_session=True,preexec_fn=checker.limits)
        obs['supervisor_pid']=process.pid
        fd=gate_read;gate_read=None;os.close(fd)
        fd=status_write;status_write=None;os.close(fd)
        selector=selectors.DefaultSelector()
        for name,stream in [('stdout',process.stdout),('stderr',process.stderr),('status',status_read)]:
            fd=stream if type(stream) is int else stream.fileno()
            os.set_blocking(fd,False);selector.register(stream,selectors.EVENT_READ,name)
        while selector.get_map():
            active()
            if guardian is not None and _pidfd_exited(guardian['pidfd']):
                # Normal guardian exit is acceptable only after original init
                # has exited; stream EOF alone cannot disable protection.
                require(_pidfd_exited(owned))
            for key,_ in selector.select(min(.1,max(0,end-time.monotonic()))):
                raw=os.read(key.fd,65536)
                if not raw:selector.unregister(key.fileobj);continue
                seen[key.data]+=len(raw)
                cap=16384 if key.data=='status' else checker.LIMIT
                room=cap-len(streams[key.data]);streams[key.data].extend(raw[:room])
                if len(raw)>room:
                    obs['output_limit_exceeded']=True;truncated.append(key.data)
                    raise ValueError('original case stream truncated')
            if domain['child'] is None and b'\n' in streams['status']:
                first=launch.parsed(bytes(streams['status']).split(b'\n',1)[0])
                require(type(first) is dict and type(first.get('child-pid')) is int)
                domain['child'],owned=launch.namespace_child(first['child-pid'])
                data=launch.canonical(domain['child'])
                launch.save(root/'namespace-observed.json',data)
                domain['namespace_observation_sha256']=launch.sha(data)
                active()
                guard_release={}
                if guarded:
                    guardian=_guardian_start(root,domain['child'],owned,domain,end,config['expires_at'],launch)
                    require(not guardian['setup']['setup_errors'])
                    guard_release=dict(guardian_ready_sha256=launch.sha(launch.read(root/'guardian-ready.json',16384)),
                        guardian_observation_sha256=launch.sha(launch.read(root/'guardian-observed.json',16384)))
                active()
                data=launch.canonical(dict(child=domain['child'],frame_sha256=launch.sha(launch.RELEASE),
                    operation_id=domain['operation_id'],registration_sha256=pin,**guard_release))
                launch.save(root/'release-intent.json',data)
                domain['release_intent_sha256']=launch.sha(data)
                active()  # fsync/STOP/clock changes must not release after cancellation.
                if guarded:require(guardian is not None and not _pidfd_exited(guardian['pidfd']))
                domain['release_attempted']=True
                require(os.write(gate_write,launch.RELEASE)==len(launch.RELEASE))
                fd=gate_write;gate_write=None;os.close(fd)
        obs['eof']=True
        obs['exit_code']=process.wait(timeout=max(.01,end-time.monotonic()));obs['reaped']=True
        active()
        require(domain['child'] is not None and domain['release_attempted'])
        lines=[launch.parsed(line) for line in bytes(streams['status']).splitlines()]
        require(len(lines)==2 and lines[0].get('child-pid')==domain['child']['pid']
            and type(lines[1]) is dict and set(lines[1])=={'exit-code'}
            and type(lines[1]['exit-code']) is int and type(obs['exit_code']) is int
            and 0<=obs['exit_code']<126 and lines[1]['exit-code']==obs['exit_code'])
        domain['namespace_init_absent']=launch.original_absent(domain['child'])
        require(domain['namespace_init_absent'])
        if guarded:domain['guardian']=_guardian_finish(guardian,root,end,launch)
        domain['state']='stopped_observed'
    except BaseException as exc:
        obs['stop_reason']=type(exc).__name__
        obs['timed_out']=isinstance(exc,(TimeoutError,subprocess.TimeoutExpired))
    finally:
        cleanup_end=min(end+3,time.monotonic()+3) if guarded else time.monotonic()+3
        child=domain['child']
        if child is not None:
            try:
                if not launch.original_absent(child):
                    require(owned is not None);signal.pidfd_send_signal(owned,signal.SIGKILL)
            except Exception as exc:error('kill-original-case-init',exc)
        if process is not None and not obs['reaped']:
            try:
                if process.poll() is None:process.kill()
            except Exception as exc:error('kill-original-bwrap',exc)
            try:process.wait(timeout=max(.01,cleanup_end-time.monotonic()));obs['reaped']=True
            except Exception as exc:error('wait-original-bwrap',exc)
        if guardian is not None:
            try:
                if not guardian['reaped']:
                    while time.monotonic()<cleanup_end:
                        found,status=os.waitpid(guardian['pid'],os.WNOHANG)
                        if found==guardian['pid']:
                            guardian['reaped']=True;guardian['exit_code']=os.waitstatus_to_exitcode(status);break
                        time.sleep(.01)
                    if not guardian['reaped']:
                        signal.pidfd_send_signal(guardian['pidfd'],signal.SIGKILL)
                        found,status=os.waitpid(guardian['pid'],os.WNOHANG)
                        if found==guardian['pid']:guardian['reaped']=True
                        require(guardian['reaped'])
            except Exception as exc:error('stop-reap-original-guardian',exc)
            finally:
                try:os.close(guardian['pidfd'])
                except Exception as exc:error('close-guardian-pidfd',exc)
        for label,fd in [('gate-read',gate_read),('gate-write',gate_write),('status-read',status_read),
                         ('status-write',status_write),('case-pidfd',owned)]:
            if fd is not None:
                try:os.close(fd)
                except Exception as exc:error('close-'+label,exc)
        if selector is not None:
            try:selector.close()
            except Exception as exc:error('close-selector',exc)
        if process is not None:
            for name in ('stdout','stderr'):
                try:getattr(process,name).close()
                except Exception as exc:error('close-'+name,exc)
        if child is not None:
            try:
                while not launch.original_absent(child) and time.monotonic()<cleanup_end:time.sleep(.02)
                domain['namespace_init_absent']=launch.original_absent(child)
            except Exception as exc:error('observe-original-case-absence',exc)
        obs['duration_seconds']=round(time.monotonic()-started,6);obs['finished_at_ns']=time.time_ns()
        domain['streams']={name:dict(sha256=launch.sha(bytes(data)),size=len(data),observed_size=seen[name],
                                    truncated=name in truncated) for name,data in streams.items()}
        for name,data in streams.items():
            try:launch.save(root/('bwrap-status' if name=='status' else name),bytes(data))
            except Exception as exc:error('preserve-'+name,exc)
        if obs['stop_reason'] or not obs['eof'] or not obs['reaped'] or not domain['namespace_init_absent']:
            domain['state']='unknown'
        # This record is preserved even after signal/wait/stream errors. Failure
        # to preserve it escapes to the outer unknown record; it never retries.
        launch.save(root/'domain.json',launch.canonical(domain))
    return obs,domain,bytes(streams['stderr']),bytes(streams['status'])


def run(pin,config,inputs,frozen,checker,launch):
    """Internal fixed launcher branch, not a user-supplied executor callback."""
    version=config['format'].rsplit('/',1)[1]
    require(version in ('2','3')
        and inputs==launch.CAPTURES/config['capture_relative_path']/'inputs')
    require(not os.path.lexists(launch.ROOT/'launch-intent.json'))
    deadline=time.monotonic()+min(90,launch.timestamp(config['expires_at'])-time.time())
    require(not launch.STOP and time.monotonic()<deadline)
    launch.save(launch.ROOT/'launch-intent.json',launch.canonical(dict(format='protected-expense-intent/'+version,
        registration_sha256=pin,registration=config,state='attempted')))
    launch.RECORDS.mkdir(mode=0o700)
    outer=dict(format='protected-expense-observation/'+version,registration_sha256=pin,operation_id=config['operation_id'],
        state='unknown',controller_completed=False,input_hashes_unchanged=False,
        all_six_cases_stopped=False,case_domain_sha256={},checker_result_sha256=None,
        failure=None,cleanup_errors=[],engineering_accepted=False,source_stop_verified=False,execution_admitted=False)
    outcomes=[]
    try:
        # Dedicated fixed trusted module instance only; never change a caller's
        # imported framework checker or execute subject bytes during validation.
        checker.INPUT=inputs;checker.OUTPUT=launch.OUTPUT/'expense-check'
        manifest,original,cases=checker.load_manifest(config['input_manifest_sha256'])
        checker.OUTPUT.mkdir(mode=0o700)
        output_identity=launch.directory(checker.OUTPUT,True)
        launch.save(checker.OUTPUT/'intent.json',checker.encoded(dict(format='expense-check-intent/'+version,
            manifest_sha256=config['input_manifest_sha256'],registration_sha256=pin,
            original=manifest,cases=list(checker.IDS),state='attempted')))
        for case in cases:
            require(not launch.STOP and time.monotonic()<deadline and time.time()<launch.timestamp(config['expires_at']))
            require(all(launch.read(path,32*launch.LIMIT if path in (launch.PYTHON,launch.BWRAP) else 4*launch.LIMIT)==raw
                        for path,raw in frozen.items()))
            root=checker.OUTPUT/case['id'];root.mkdir(mode=0o700);(root/'work').mkdir(mode=0o700)
            launch.save(root/'input.csv',case['csv'].encode())
            if 'preexisting_output' in case:launch.save(root/'work/output.json',case['preexisting_output'].encode())
            work_identity=launch.directory(root/'work',True)
            obs,domain,stderr,status=capture(root,config,pin,inputs,deadline,checker,launch)
            domain_raw=launch.read(root/'domain.json');domain_hash=launch.sha(domain_raw)
            require(launch.parsed(domain_raw)==domain)
            output=None;outcome='unverifiable'
            try:
                require(work_identity==launch.directory(root/'work',True)
                    and launch.read(root/'input.csv')==case['csv'].encode()
                    and set(p.name for p in (root/'work').iterdir())<= {'output.json'})
                if os.path.lexists(root/'work/output.json'):
                    output=launch.read(root/'work/output.json');launch.save(root/'output.raw',output)
                require(all(launch.read(inputs/name)==raw for name,raw in original.items()))
                if domain['state']=='stopped_observed':outcome=checker.case_result(case,obs,stderr,output,status)
            except (ValueError,OSError) as exc:
                obs['validation_error']=type(exc).__name__
            stdout=launch.read(root/'stdout')
            row=dict(case_id=case['id'],status=outcome,process=obs,domain_sha256=domain_hash,
                stdout_sha256=launch.sha(stdout),stderr_sha256=launch.sha(stderr),bwrap_status_sha256=launch.sha(status),
                stdout_size=len(stdout),stderr_size=len(stderr),output_sha256=launch.sha(output) if output is not None else None)
            launch.save(root/'terminal.json',checker.encoded(row));outcomes.append(row)
            outer['case_domain_sha256'][case['id']]=domain_hash
            if outcome=='unverifiable':break
        require(launch.directory(checker.OUTPUT,True)==output_identity)
        require(not launch.STOP and time.monotonic()<deadline and time.time()<launch.timestamp(config['expires_at']))
        outer['input_hashes_unchanged']=all(launch.read(path,32*launch.LIMIT if path in (launch.PYTHON,launch.BWRAP) else 4*launch.LIMIT)==raw
                                          for path,raw in frozen.items())
        require(outer['input_hashes_unchanged'])
        complete=len(outcomes)==6 and all(row['status'] in ('passed','failed') for row in outcomes)
        report=dict(format='expense-check-result/'+version,manifest_sha256=config['input_manifest_sha256'],registration_sha256=pin,
            original=manifest,cases=outcomes,total=6,passed=sum(row['status']=='passed' for row in outcomes),
            status='observed' if complete else 'incomplete',engineering_accepted=False,
            source_stop_verified=False,checker_domain_admission='not_asserted')
        launch.save(checker.OUTPUT/'result.json',checker.encoded(report))
        outer['checker_result_sha256']=launch.sha(launch.read(checker.OUTPUT/'result.json'))
        outer['all_six_cases_stopped']=complete
        outer['controller_completed']=True
        # Business failure is a complete observation. An unverifiable case or
        # incomplete case list is unknown, even when its known init is absent.
        if complete:outer['state']='process_observed'
    except BaseException as exc:
        outer['failure']=type(exc).__name__
    finally:
        launch.save(launch.ROOT/'launch-result.json',launch.canonical(outer))
    return outer
