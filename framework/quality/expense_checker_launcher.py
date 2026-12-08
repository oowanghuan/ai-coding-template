"""Fixed protected expense-checker versions; SOURCE, not runtime admission.

Prospective trusted outside copy at ROOT/control/checker-launcher.py. Exactly
one original capture, no arbitrary path/argv, no Store/grant/recovery operation.
V1 retains its original nested outer-namespace contract and historical records.
V2 keeps the fixed trusted stdlib checker outside and gates each of six separate
case PID1 namespaces. Each case receives only artifact/input/work and the fixed
gate entry, never the oracle or protected records. No v1 outer stop observation
is accepted in place of v2's six original case stop observations.

UID 1000 is the existing Ubuntu account, not a new account/permission change.
Namespace UID remapping is not a substitute for actual isolation. Descriptor
closure, PID1 parent-death, protected-file exclusion and the actual single-level
boundary need exact independent no-model admission before activating v2. The
host AppArmor/sysctl policy is unchanged. V1's nested failure is not retried.
Existing/partial/unknown original attempts are never retried or assigned new IDs.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import resource
import select
import selectors
import signal
import stat
import subprocess
import sys
import time
import types
from datetime import datetime, timezone

ROOT=Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-checker-20261207')
CONTROL=ROOT/'control'
LAUNCHER=CONTROL/'checker-launcher.py'
CHECKER=CONTROL/'expense_checker.py'
SINGLE=CONTROL/'expense_checker_single.py'
CONFIG=CONTROL/'launch.json'
REVIEW=CONTROL/'checker-review.json'
CAPTURES=ROOT/'captures'
OUTPUT=ROOT/'output'
RECORDS=ROOT/'records'
PYTHON=Path('/usr/bin/python3.14')
BWRAP=Path('/usr/bin/bwrap')
PYTHON_SHA='b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700'
BWRAP_SHA='523da3e7399044be5163aee6f57a77a6bef7454376e28f0a0627920bae1b76b6'
HASH=re.compile(r'[0-9a-f]{64}\Z')
INPUTS=frozenset(('expense-check.json','subject/expense_summary.py','acceptance-cases.json',
    'source-receipt.json','domain-review.json','checkpoint.json','checkpoint-record.json','binding.json'))
RELEASE=b'V4-PROTECTED-CHECKER\n'
LIMIT=1048576
STOP=False


def require(value):
    if not value:raise ValueError('original protected checker boundary not established')


def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def parsed(raw):
    def pairs(items):
        value={}
        for key,item in items:
            require(key not in value);value[key]=item
        return value
    return json.loads(raw,object_pairs_hook=pairs,
        parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite original input')))


def identity(info):
    return tuple(getattr(info,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_nlink','st_size','st_mtime_ns','st_ctime_ns'))


def directory(path,private=False):
    require(path.is_absolute())
    for ancestor in reversed((path,*path.parents)):require(stat.S_ISDIR(ancestor.lstat().st_mode))
    info=path.stat()
    if private:require(info.st_uid==os.geteuid() and not info.st_mode&0o077)
    return info.st_dev,info.st_ino


def read(path,limit=LIMIT):
    parent=directory(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=limit)
        raw=bytearray()
        while len(raw)<=limit:
            part=os.read(fd,min(65536,limit+1-len(raw)))
            if not part:break
            raw.extend(part)
        require(len(raw)==before.st_size and identity(before)==identity(os.fstat(fd))==identity(path.lstat())
                and directory(path.parent)==parent)
        return bytes(raw)
    finally:os.close(fd)


def save(path,raw):
    directory(path.parent,True)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        with os.fdopen(fd,'wb',closefd=False) as stream:
            stream.write(raw);stream.flush();os.fsync(fd)
    finally:os.close(fd)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:os.fsync(fd)
    finally:os.close(fd)


def timestamp(value):
    require(type(value) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',value))
    return datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()


def load(pin):
    require(type(pin) is str and HASH.fullmatch(pin))
    raw=read(CONFIG);require(sha(raw)==pin);config=parsed(raw)
    fields={'format','operation_id','capture_relative_path','capture_request_sha256','capture_result_sha256',
        'capture_files_sha256','input_manifest_sha256','inputs_sha256','checker_sha256','launcher_sha256',
        'review_sha256','created_at','expires_at'}
    require(type(config) is dict)
    version=config.get('format')
    require(version in ('protected-expense-launch/1','protected-expense-launch/2','protected-expense-launch/3'))
    if version in ('protected-expense-launch/2','protected-expense-launch/3'):fields=fields|{'single_sha256'}
    require(set(config)==fields)
    require(type(config['operation_id']) is str and re.fullmatch('[A-Za-z0-9_.:-]{1,160}',config['operation_id']))
    require(config['capture_relative_path']=='capture-'+sha(canonical(config['operation_id'])))
    for key in fields:
        if key.endswith('_sha256') and key!='inputs_sha256':require(type(config[key]) is str and HASH.fullmatch(config[key]))
    require(type(config['inputs_sha256']) is dict and set(config['inputs_sha256'])==INPUTS
        and all(type(v) is str and HASH.fullmatch(v) for v in config['inputs_sha256'].values()))
    require(0<timestamp(config['expires_at'])-timestamp(config['created_at'])<=180
        and timestamp(config['created_at'])<=time.time()<timestamp(config['expires_at']))
    for path in (ROOT,CONTROL,CAPTURES,OUTPUT):directory(path,True)
    require(not list(OUTPUT.iterdir()))
    capture=CAPTURES/config['capture_relative_path'];directory(capture,True)
    inputs=capture/'inputs';directory(inputs,True);directory(inputs/'subject',True)
    require({p.name for p in inputs.iterdir()}==(INPUTS-{'subject/expense_summary.py'})|{'subject'}
            and {p.name for p in (inputs/'subject').iterdir()}=={'expense_summary.py'})
    frozen={CONFIG:raw,REVIEW:read(REVIEW),CHECKER:read(CHECKER),LAUNCHER:read(LAUNCHER),
        capture/'intent.json':read(capture/'intent.json'),capture/'result.json':read(capture/'result.json'),
        capture/'files.json':read(capture/'files.json',4*LIMIT)}
    if version in ('protected-expense-launch/2','protected-expense-launch/3'):
        frozen[SINGLE]=read(SINGLE)
        require(sha(frozen[SINGLE])==config['single_sha256'])
    for path,key in ((REVIEW,'review_sha256'),(CHECKER,'checker_sha256'),(LAUNCHER,'launcher_sha256'),
            (capture/'intent.json','capture_request_sha256'),(capture/'result.json','capture_result_sha256'),
            (capture/'files.json','capture_files_sha256')):require(sha(frozen[path])==config[key])
    request=parsed(frozen[capture/'intent.json']);result=parsed(frozen[capture/'result.json'])
    require(request['operation_id']==result['operation_id']==config['operation_id']
        and result['relative_path']==config['capture_relative_path']
        and result['input_manifest_sha256']==config['input_manifest_sha256']
        and result['files_sha256']==config['capture_files_sha256']
        and result['provisional'] is True and result['engineering_accepted'] is False)
    inventory=parsed(frozen[capture/'files.json'])
    require(inventory['format']=='native-capture-files/1')
    for name in sorted(INPUTS):
        data=read(inputs/name,65536 if name=='subject/expense_summary.py' else LIMIT)
        require(sha(data)==config['inputs_sha256'][name]==inventory['sha256']['inputs/'+name]);frozen[inputs/name]=data
    require(sha(frozen[inputs/'expense-check.json'])==config['input_manifest_sha256'])
    manifest=parsed(frozen[inputs/'expense-check.json'])
    require(manifest['operation_id']==config['operation_id']
        and manifest['invocation_id']==request['invocation_id']
        and manifest['checkpoint_id']==result['checkpoint_id']
        and manifest['artifact_sha256']==result['artifact_sha256']==request['artifact_sha256'])
    for path,pin in ((PYTHON,PYTHON_SHA),(BWRAP,BWRAP_SHA)):
        data=read(path,32*LIMIT);require(sha(data)==pin);frozen[path]=data
    return config,inputs,frozen


def command(inputs,manifest_pin,gate_fd,status_fd):
    """Fixed outer view. bwrap's --block-fd EOF is NOT a release barrier.

    --as-pid-1 preserves --sync-fd for our pinned trusted entry (upstream 0.11.0
    bubblewrap.c:3337). That entry accepts our exact frame AND EOF, then execs
    the existing checker without changing the namespace init PID/start time.
    """
    require(type(manifest_pin) is str and HASH.fullmatch(manifest_pin)
        and all(type(v) is int and v>=3 for v in (gate_fd,status_fd)) and gate_fd!=status_fd)
    argv=[str(BWRAP),'--json-status-fd',str(status_fd),'--sync-fd',str(gate_fd),
        '--unshare-user','--unshare-pid','--unshare-net','--unshare-ipc','--unshare-uts',
        '--unshare-cgroup','--as-pid-1','--die-with-parent','--new-session','--cap-drop','ALL',
        '--clearenv','--setenv','PATH','/usr/bin','--setenv','HOME','/tmp','--setenv','LANG','C.UTF-8',
        '--dir','/usr','--dir','/usr/bin','--dir','/usr/lib',
        '--ro-bind',str(PYTHON),'/usr/bin/python3.14','--ro-bind',str(BWRAP),'/usr/bin/bwrap',
        '--ro-bind','/usr/lib/python3.14','/usr/lib/python3.14',
        '--ro-bind','/usr/lib/x86_64-linux-gnu','/usr/lib/x86_64-linux-gnu',
        '--symlink','usr/lib','/lib','--symlink','usr/lib/x86_64-linux-gnu','/lib64',
        '--proc','/proc','--dev','/dev','--tmpfs','/tmp','--dir','/input','--dir','/input/subject','--dir','/control',
        '--ro-bind',str(LAUNCHER),'/control/checker-launcher.py',
        '--ro-bind',str(CHECKER),'/control/expense_checker.py']
    for name in sorted(INPUTS):argv+=['--ro-bind',str(inputs/name),'/input/'+name]
    argv+=['--bind',str(OUTPUT),'/output','--chdir','/', '--',str(PYTHON),'-I','-B','-S',
           '/control/checker-launcher.py','inside',str(gate_fd),manifest_pin]
    return argv


def inside(gate_fd,pin):
    require(sys.platform=='linux' and os.getpid()==1 and os.geteuid()!=0
        and type(gate_fd) is int and gate_fd>=3 and type(pin) is str and HASH.fullmatch(pin))
    end=time.monotonic()+5;raw=b''
    try:
        while time.monotonic()<end:
            ready,_,_=select.select([gate_fd],[],[],max(0,end-time.monotonic()))
            if not ready:raise TimeoutError('original checker release absent')
            part=os.read(gate_fd,len(RELEASE)+1-len(raw))
            if not part:
                require(raw==RELEASE);break
            raw+=part;require(len(raw)<=len(RELEASE) and RELEASE.startswith(raw))
        else:raise TimeoutError('original checker release absent')
    finally:os.close(gate_fd)
    require(sha(read(Path('/input/expense-check.json')))==pin)
    require(time.monotonic()<end)  # A slow manifest read does not renew the gate window.
    os.execve(str(PYTHON),[str(PYTHON),'-I','-B','-S','/control/expense_checker.py',pin],
              {'PATH':'/usr/bin','HOME':'/tmp','LANG':'C.UTF-8'})


def inside_case(gate_fd,artifact_pin,input_pin,expires_at):
    """V2 fixed case PID1: exact frame AND EOF before executing the artifact.

    No oracle, receipt, Store, host path, arbitrary argv or module import is
    available here. This is the only untrusted-code transition in v2.
    """
    require(sys.platform=='linux' and os.getpid()==1 and os.geteuid()!=0
        and type(gate_fd) is int and gate_fd>=3
        and all(type(pin) is str and HASH.fullmatch(pin) for pin in (artifact_pin,input_pin)))
    expiry=timestamp(expires_at);require(time.time()<expiry)
    end=time.monotonic()+5;raw=b''
    try:
        while time.monotonic()<end:
            ready,_,_=select.select([gate_fd],[],[],max(0,end-time.monotonic()))
            if not ready:raise TimeoutError('original case release absent')
            part=os.read(gate_fd,len(RELEASE)+1-len(raw))
            if not part:
                require(raw==RELEASE);break
            raw+=part;require(len(raw)<=len(RELEASE) and RELEASE.startswith(raw))
        else:raise TimeoutError('original case release absent')
    finally:os.close(gate_fd)
    require(sha(read(Path('/case/expense_summary.py'),65536))==artifact_pin
        and sha(read(Path('/case/input.csv')))==input_pin and time.monotonic()<end and time.time()<expiry)
    os.execve(str(PYTHON),[str(PYTHON),'-I','-B','-S','/case/expense_summary.py',
        '/case/input.csv','--output','/work/output.json'],
        {'PATH':'/usr/bin','HOME':'/tmp','LANG':'C.UTF-8'})


def proc_start(pid):
    require(type(pid) is int and pid>1)
    path=Path('/proc')/str(pid)/'stat'
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:raw=os.read(fd,4097)
    finally:os.close(fd)
    require(len(raw)<=4096);return int(raw.rsplit(b')',1)[1].split()[19])


def namespace_child(pid):
    """Only the original PID from our pinned bwrap status stream, never scan."""
    start=proc_start(pid);path=Path('/proc')/str(pid)
    owned=os.pidfd_open(pid,0)  # Never signal a recyclable PID after a userspace check.
    try:
        fd=os.open(path/'status',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
        try:raw=os.read(fd,65537)
        finally:os.close(fd)
        require(len(raw)<=65536)
        rows={}
        for line in raw.decode('ascii').splitlines():
            key,value=line.split(':',1);require(key not in rows);rows[key]=value
        require(rows['NSpid'].split()==[str(pid),'1'] and rows['Uid'].split()==['1000']*4)
        # /proc/<OWNED>/ns/pid is intentionally a kernel magic link, not a user path.
        ns=os.stat(path/'ns/pid');host=os.stat(Path('/proc')/str(os.getpid())/'ns/pid')
        require((ns.st_dev,ns.st_ino)!=(host.st_dev,host.st_ino) and proc_start(pid)==start)
        value=dict(pid=pid,start_ticks=start,pid_namespace={'device':ns.st_dev,'inode':ns.st_ino},
                   status_sha256=sha(raw),namespace_pid=1)
        return value,owned
    except BaseException:
        os.close(owned);raise


def original_absent(child):
    try:return proc_start(child['pid'])!=child['start_ticks']
    except FileNotFoundError:return True


def limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(LIMIT,LIMIT))
    resource.setrlimit(resource.RLIMIT_CPU,(60,60))
    resource.setrlimit(resource.RLIMIT_AS,(512*LIMIT,512*LIMIT))
    resource.setrlimit(resource.RLIMIT_NOFILE,(128,128))


def stop_requested(signum,frame):
    global STOP
    STOP=True


def _platform():
    require(sys.platform=='linux' and os.getuid()==os.geteuid()==1000 and not STOP)


def run(pin):
    _platform()
    config,inputs,frozen=load(pin)
    if config['format'] in ('protected-expense-launch/2','protected-expense-launch/3'):
        # Only these two fixed, externally pinned trusted stdlib files execute
        # outside the case namespace. Never compile/import the captured subject.
        # Dedicated module instances keep repository imports and v1 globals intact.
        checker=types.ModuleType('fixed_expense_checker')
        exec(compile(frozen[CHECKER],str(CHECKER),'exec'),checker.__dict__)
        single=types.ModuleType('fixed_expense_checker_single')
        exec(compile(frozen[SINGLE],str(SINGLE),'exec'),single.__dict__)
        return single.run(pin,config,inputs,frozen,checker,sys.modules[__name__])
    # These original exclusive files are not PMO state, nor a new attempt ID.
    require(not (ROOT/'launch-intent.json').exists() and not (ROOT/'launch-intent.json').is_symlink())
    deadline=time.monotonic()+min(90,timestamp(config['expires_at'])-time.time())
    require(deadline>time.monotonic())
    save(ROOT/'launch-intent.json',canonical(dict(format='protected-expense-intent/1',
        registration_sha256=pin,registration=config,state='attempted')))
    RECORDS.mkdir(mode=0o700)
    streams={k:bytearray() for k in ('stdout','stderr','status')}
    result=dict(format='protected-expense-observation/1',registration_sha256=pin,
        operation_id=config['operation_id'],state='unknown',process_exit_code=None,eof=False,reaped=False,
        child=None,release_attempted=False,namespace_init_absent=False,input_hashes_unchanged=False,
        checker_result_sha256=None,cleanup_errors=[],failure=None,engineering_accepted=False,
        source_stop_verified=False,execution_admitted=False,output_limit_exceeded=False,
        truncated_streams=[],observed_stream_bytes={k:0 for k in streams})
    process=None;selector=None;gate_read=gate_write=status_read=status_write=child_fd=None
    try:
        gate_read,gate_write=os.pipe2(os.O_CLOEXEC)
        status_read,status_write=os.pipe2(os.O_CLOEXEC)
        argv=command(inputs,config['input_manifest_sha256'],gate_read,status_write)
        save(RECORDS/'process-intent.json',canonical(dict(argv=argv,registration_sha256=pin,state='attempted')))
        require(not STOP and time.monotonic()<deadline and time.time()<timestamp(config['expires_at']))
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            cwd='/',env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},close_fds=True,
            pass_fds=(gate_read,status_write),start_new_session=True,preexec_fn=limits)
        fd=gate_read;gate_read=None;os.close(fd)
        fd=status_write;status_write=None;os.close(fd)
        selector=selectors.DefaultSelector()
        for name,stream in [('stdout',process.stdout),('stderr',process.stderr),('status',status_read)]:
            fd=stream if type(stream) is int else stream.fileno()
            os.set_blocking(fd,False);selector.register(stream,selectors.EVENT_READ,name)
        while selector.get_map():
            require(not STOP)
            if time.monotonic()>=deadline or time.time()>=timestamp(config['expires_at']):
                raise TimeoutError('original checker deadline')
            for key,_ in selector.select(min(.1,max(0,deadline-time.monotonic()))):
                raw=os.read(key.fd,65536)
                if not raw:selector.unregister(key.fileobj);continue
                limit=16384 if key.data=='status' else 65536
                result['observed_stream_bytes'][key.data]+=len(raw)
                remaining=limit-len(streams[key.data]);streams[key.data].extend(raw[:remaining])
                if len(raw)>remaining:
                    result['output_limit_exceeded']=True;result['truncated_streams'].append(key.data)
                    raise ValueError('bounded original stream truncated')
            if result['child'] is None and b'\n' in streams['status']:
                first=parsed(bytes(streams['status']).split(b'\n',1)[0])
                require(type(first) is dict and type(first.get('child-pid')) is int)
                result['child'],child_fd=namespace_child(first['child-pid'])
                save(RECORDS/'namespace-observed.json',canonical(result['child']))
                require(not STOP and time.monotonic()<deadline and time.time()<timestamp(config['expires_at']))
                save(RECORDS/'release-intent.json',canonical(dict(child=result['child'],frame_sha256=sha(RELEASE))))
                require(not STOP and time.monotonic()<deadline and time.time()<timestamp(config['expires_at']))
                result['release_attempted']=True
                require(os.write(gate_write,RELEASE)==len(RELEASE))
                fd=gate_write;gate_write=None;os.close(fd)
        result['eof']=True
        result['process_exit_code']=process.wait(timeout=max(.01,deadline-time.monotonic()));result['reaped']=True
        require(time.monotonic()<=deadline and time.time()<=timestamp(config['expires_at'])
            and result['child'] is not None and result['release_attempted'])
        status=[parsed(line) for line in bytes(streams['status']).splitlines()]
        require(len(status)==2 and status[0].get('child-pid')==result['child']['pid']
            and type(status[1]) is dict and set(status[1])=={'exit-code'}
            and type(status[1]['exit-code']) is int and 0<=status[1]['exit-code']<=255
            and status[1]['exit-code']==result['process_exit_code'])
        result['namespace_init_absent']=original_absent(result['child'])
        require(result['namespace_init_absent'])
        result['input_hashes_unchanged']=all(read(path,32*LIMIT if path in (PYTHON,BWRAP) else 4*LIMIT)==raw for path,raw in frozen.items())
        require(result['input_hashes_unchanged'])
        # Exit0 is not six-case success; the existing strict reader evaluates
        # these original bytes separately and never accepts this outer summary.
        output=OUTPUT/'expense-check/result.json'
        if output.exists():result['checker_result_sha256']=sha(read(output))
        result['state']='process_observed'
    except BaseException as exc:
        result['failure']=type(exc).__name__
    finally:
        cleanup_end=time.monotonic()+10
        def error(step,exc):result['cleanup_errors'].append(dict(step=step,error_type=type(exc).__name__,errno=getattr(exc,'errno',None)))
        child=result['child']
        if child is not None:
            try:
                if not original_absent(child):
                    require(child_fd is not None)
                    signal.pidfd_send_signal(child_fd,signal.SIGKILL)
            except Exception as exc:error('kill-original-namespace-init',exc)
        if process is not None and not result['reaped']:
            try:
                if process.poll() is None:process.kill()  # Original owned handle; PDEATHSIG is separately due for validation.
            except Exception as exc:error('kill-original-bwrap',exc)
            try:
                process.wait(timeout=max(.01,cleanup_end-time.monotonic()));result['reaped']=True
            except Exception as exc:error('wait-original-bwrap',exc)
        # Gate EOF without the exact frame never starts the checker. Each close
        # is independent; raw streams survive close/signal/wait errors.
        for label,fd in [('gate-read',gate_read),('gate-write',gate_write),('status-read',status_read),('status-write',status_write),('child-pidfd',child_fd)]:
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
                while not original_absent(child) and time.monotonic()<cleanup_end:time.sleep(.02)
                result['namespace_init_absent']=original_absent(child)
            except Exception as exc:error('observe-original-init-absence',exc)
        for name,data in streams.items():
            try:save(RECORDS/name,bytes(data))
            except Exception as exc:error('preserve-'+name,exc)
        if result['cleanup_errors'] or not result['reaped'] or not result['namespace_init_absent'] or not result['eof']:
            result['state']='unknown'
        result['streams']={name:dict(sha256=sha(bytes(data)),size=len(data),
            observed_size=result['observed_stream_bytes'][name],truncated=name in result['truncated_streams'])
            for name,data in streams.items()}
        save(ROOT/'launch-result.json',canonical(result))
    return result


def main(argv=None):
    argv=sys.argv if argv is None else argv
    if len(argv)==4 and argv[0]=='/control/checker-launcher.py' and argv[1]=='inside':
        require(re.fullmatch('[0-9]+',argv[2]) is not None)
        inside(int(argv[2]),argv[3]);raise AssertionError('fixed checker exec returned')
    if len(argv)==6 and argv[0]=='/control/checker-launcher.py' and argv[1]=='inside-case':
        require(re.fullmatch('[0-9]+',argv[2]) is not None)
        inside_case(int(argv[2]),argv[3],argv[4],argv[5]);raise AssertionError('fixed case exec returned')
    require(len(argv)==2 and argv[0]==str(LAUNCHER))
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,stop_requested)
    result=run(argv[1])
    print(json.dumps({k:result[k] for k in ('format','operation_id','state','checker_result_sha256','engineering_accepted')}))
    return 0 if result['state']=='process_observed' else 2


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:raise SystemExit(2)
