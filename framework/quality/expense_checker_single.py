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
import signal
import subprocess
import time


def require(value):
    if not value:raise ValueError('original single-level checker boundary unresolved')


def validate_domain(domain,namespace_raw,release_raw,streams,*,pin,operation_id,case_id,release_frame,parse):
    """Read-only exact record validation, not a fresh OS stop observation."""
    sha=lambda raw:hashlib.sha256(raw).hexdigest()
    same=lambda left,right:json.dumps(left,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(right,sort_keys=True,separators=(',',':'),allow_nan=False)
    require(type(domain) is dict and set(domain)=={'format','registration_sha256','operation_id','case_id',
        'child','release_attempted','namespace_init_absent','namespace_observation_sha256',
        'release_intent_sha256','streams','cleanup_errors','state','writer_stop_confirmed'}
        and domain['format']=='expense-case-domain/2' and domain['registration_sha256']==pin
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
    require(sha(namespace_raw)==domain['namespace_observation_sha256'] and same(parse(namespace_raw),child)
        and sha(release_raw)==domain['release_intent_sha256']
        and same(parse(release_raw),dict(child=child,frame_sha256=sha(release_frame),operation_id=operation_id,registration_sha256=pin))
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
    started=time.monotonic();end=min(deadline,started+10)
    expiry=launch.timestamp(config['expires_at'])
    streams={name:bytearray() for name in ('stdout','stderr','status')}
    seen={name:0 for name in streams};truncated=[]
    process=None;selector=None;gate_read=gate_write=status_read=status_write=owned=None
    obs=dict(exit_code=None,eof=False,reaped=False,stop_reason=None,
        whole_domain_stop='not_asserted',duration_seconds=None,attempted_at_ns=time.time_ns(),
        finished_at_ns=None,supervisor_pid=None,launch_attempted=False,
        output_limit_exceeded=False,timed_out=False,cleanup_errors=[])
    domain=dict(format='expense-case-domain/2',registration_sha256=pin,
        operation_id=config['operation_id']+':'+root.name,case_id=root.name,
        child=None,release_attempted=False,namespace_init_absent=False,
        namespace_observation_sha256=None,release_intent_sha256=None,
        streams={},cleanup_errors=[],state='unknown',writer_stop_confirmed=False)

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
        launch.save(root/'intent.json',launch.canonical(dict(format='expense-case-intent/2',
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
                data=launch.canonical(dict(child=domain['child'],frame_sha256=launch.sha(launch.RELEASE),
                    operation_id=domain['operation_id'],registration_sha256=pin))
                launch.save(root/'release-intent.json',data)
                domain['release_intent_sha256']=launch.sha(data)
                active()  # fsync/STOP/clock changes must not release after cancellation.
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
        domain['state']='stopped_observed'
    except BaseException as exc:
        obs['stop_reason']=type(exc).__name__
        obs['timed_out']=isinstance(exc,(TimeoutError,subprocess.TimeoutExpired))
    finally:
        cleanup_end=time.monotonic()+3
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
    require(config['format']=='protected-expense-launch/2'
        and inputs==launch.CAPTURES/config['capture_relative_path']/'inputs')
    require(not os.path.lexists(launch.ROOT/'launch-intent.json'))
    deadline=time.monotonic()+min(90,launch.timestamp(config['expires_at'])-time.time())
    require(not launch.STOP and time.monotonic()<deadline)
    launch.save(launch.ROOT/'launch-intent.json',launch.canonical(dict(format='protected-expense-intent/2',
        registration_sha256=pin,registration=config,state='attempted')))
    launch.RECORDS.mkdir(mode=0o700)
    outer=dict(format='protected-expense-observation/2',registration_sha256=pin,operation_id=config['operation_id'],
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
        launch.save(checker.OUTPUT/'intent.json',checker.encoded(dict(format='expense-check-intent/2',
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
        report=dict(format='expense-check-result/2',manifest_sha256=config['input_manifest_sha256'],registration_sha256=pin,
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
