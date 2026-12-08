"""Fixed prospective guardian canary manager. SOURCE ONLY / NOT_RUN.
Three new source-change slots, not retries of the preserved v2 failed operation.
No browser input, generic commands, remote access, grant or Store mutation.
Runtime registration, installation and independent exact admission are external.
"""
import base64,hashlib,json,os,re,selectors,select,signal,stat,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
BASE=Path('/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-manager-20261208')
MANAGER=BASE/'control/manager.py'
PYTHON=Path('/usr/bin/python3.14');BWRAP=Path('/usr/bin/bwrap')
PYTHON_SHA='b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700'
BWRAP_SHA='523da3e7399044be5163aee6f57a77a6bef7454376e28f0a0627920bae1b76b6'
SINGLE_SHA='2a950ff179cd77afc31443b4416af92cd00b3da9144d83803d35591a7ca2941f'
CHECKER_SHA='ddcdc61981200a743cc10f7648bf0c5389fe61a8d3e139aadd4499281c976c25'
PROBE_SHA='292158d50e7393172cc082a73cb9dc2557aa5a2f8d259f8ec330134bf6f57b90'
FAILED_PARENT_SHA='22690931abdbad7d3fe040b8d62744ba076a3397c2ee55456d06f18b218a66fd'
RESULT110_SHA='ca9eeeb24a90f6dca7382a51c23df5582a88af15d861dcccadbfa3993bd57ad3'
LIBRARIES=(Path('/usr/lib/python3.14'),Path('/usr/lib/x86_64-linux-gnu'))
HASH=re.compile(r'[0-9a-f]{64}\Z');LIMIT=1048576;STOP=False
RELEASE=b'V4-PROTECTED-CHECKER\n'
IDS=('ordinary_and_negative','decimal_precision','unicode_crlf','empty_table','invalid_amount_preserves_output','invalid_header_no_output')
INPUTS=frozenset(('expense-check.json','subject/expense_summary.py','acceptance-cases.json','source-receipt.json','domain-review.json','checkpoint.json','checkpoint-record.json','binding.json'))
GUARD_FILES=('guardian-intent.json','guardian-fork.json','guardian-ready.json','guardian-observed.json','guardian-result.json')
ROOT=CONTROL=LAUNCHER=CHECKER=SINGLE=CONFIG=REVIEW=CAPTURES=OUTPUT=RECORDS=None
ROOTS={'positive': '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208', 'gate-eof': '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208', 'parent-death': '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208'}
VARIANTS={'positive': '57bc16eb2a588ca9e6381b5f82368bbdac302053ae97272a7df9a888ba167219', 'gate-eof': '16ba584ce1e44d6ed28ee6a95c666b98d0f9ad2ae63191f7ac834132f78c363b', 'parent-death': '838a22c1e53c27674f2d91ab77cd12ba6c5aed8de45ea770ea5322de89b5ef40'}
RUNTIME_LARGE_IDENTITIES={'/usr/lib/x86_64-linux-gnu/libLLVM.so.21.1': (64512, 1604276, 33188, 0, 1, 138567144, 1773841930000000000, 1785185167399690402), '/usr/lib/x86_64-linux-gnu/libclang-cpp.so.21.1': (64512, 1604325, 33188, 0, 1, 60307904, 1773841930000000000, 1785185169058646607)}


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

def runtime_file_limit(path, info):
    # Only the two exact metadata-observed original objects exceed32MiB.
    expected = RUNTIME_LARGE_IDENTITIES.get(str(path))
    if expected is not None:
        require(identity(info) == expected)
        return expected[5]
    require(info.st_size <= 32*LIMIT)
    return 32*LIMIT

def runtime_inventory():
    """Two literal system runtime trees only; never home/credentials discovery.

    Record symlink text without following it. The actual bind still resolves it
    inside the restricted namespace. Root-owned non-writable system trees are
    not a statement that arbitrary future additions are admitted.
    """
    result={};total=0
    for root in LIBRARIES:
        directory(root)
        for current,dirs,files in os.walk(root,followlinks=False):
            for path in [Path(current),*(Path(current)/n for n in sorted(dirs+files))]:
                name=str(path)
                if name in result:continue
                info=path.lstat();require(info.st_uid==0 and (stat.S_ISLNK(info.st_mode) or not info.st_mode&0o022))
                if stat.S_ISLNK(info.st_mode):value={'kind':'symlink','target':os.readlink(path)}
                elif stat.S_ISDIR(info.st_mode):value={'kind':'directory'}
                else:
                    data=read(path,runtime_file_limit(path,info));total+=len(data);require(total<=1024*LIMIT)
                    value={'kind':'file','size':len(data),'sha256':sha(data)}
                result[name]=value;require(len(result)<=32768)
    return result

def guard(deadline,expiry):
    require(not STOP and time.monotonic()<deadline and time.time()<expiry)

def marker(path):
    raw=read(path,65536);value=parsed(raw)
    require(type(value) is dict and set(value)=={'public_canary_tick','writer_deadline_monotonic_ns','parent_return_not_before_ns'}
      and type(value['public_canary_tick']) is str and re.fullmatch('[0-9]{8}',value['public_canary_tick'])
      and type(value['writer_deadline_monotonic_ns']) is str
      and re.fullmatch('[0-9]{1,20}',value['writer_deadline_monotonic_ns'])
      and type(value['parent_return_not_before_ns']) is str
      and re.fullmatch('[0-9]{1,20}',value['parent_return_not_before_ns']))
    return {'size':len(raw),'sha256':sha(raw),'base64':base64.b64encode(raw).decode(),
      'tick':int(value['public_canary_tick']),'writer_deadline_monotonic_ns':int(value['writer_deadline_monotonic_ns']),
      'parent_return_not_before_ns':int(value['parent_return_not_before_ns'])}

def live_marker_pair(path,deadline,expiry):
    """Read-only, fixed owned marker. A naturally finished writer cannot pass."""
    until=time.monotonic()+.2;first=None
    while time.monotonic()<until:
        guard(deadline,expiry)
        try:current=marker(path)
        except (ValueError,OSError):
            time.sleep(.005);continue  # Concurrent owned fixed-length writes only.
        require(current['writer_deadline_monotonic_ns']-time.monotonic_ns()>2_000_000_000
          and current['parent_return_not_before_ns']-time.monotonic_ns()>1_200_000_000)
        if first is None:first=current
        elif current['tick']>first['tick']:
            require(current['writer_deadline_monotonic_ns']==first['writer_deadline_monotonic_ns']
              and current['parent_return_not_before_ns']==first['parent_return_not_before_ns'])
            return {'first':first,'second':current,'observed_monotonic_ns':time.monotonic_ns()}
        time.sleep(.005)
    raise ValueError('original owned writer not freshly advancing')

def kill_window(pair):
    now=time.monotonic_ns()
    require(0<=now-pair['observed_monotonic_ns']<200_000_000
      and pair['second']['writer_deadline_monotonic_ns']-now>1_000_000_000
      and pair['second']['parent_return_not_before_ns']-now>1_000_000_000)

def death_window(pair,kill_ns,observed_ns):
    # Actual absence+EOF must precede the FIRST case's earliest normal return.
    # A later natural completion can never repair this original negative result.
    require(kill_ns<=observed_ns<min(kill_ns+500_000_000,
      pair['second']['parent_return_not_before_ns']-500_000_000))

def stopped_markers(paths,deadline,expiry):
    first={str(p.relative_to(OUTPUT)):marker(p) for p in paths}
    until=time.monotonic()+.5
    while time.monotonic()<until:
        guard(deadline,expiry);time.sleep(.01)
        require({str(p.relative_to(OUTPUT)):marker(p) for p in paths}==first)
    return first

def same_original_child(original,current):
    """/proc/status is a timestamped observation, not a stable identity hash.

    Preserve both observations. Only kernel identity fields stay equal across
    the gate entry's exec of the probe; Vm/state/context-switch counts change.
    """
    fields={'pid','start_ticks','pid_namespace','status_sha256','namespace_pid'}
    require(type(original) is dict and type(current) is dict and set(original)==set(current)==fields)
    for value in (original,current):
        require(type(value['status_sha256']) is str and HASH.fullmatch(value['status_sha256']))
    stable=fields-{'status_sha256'}
    require(canonical({k:original[k] for k in stable})==canonical({k:current[k] for k in stable}))

def proc_bytes(path,limit=65536):
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        data=os.read(fd,limit+1);require(len(data)<=limit);return data
    finally:os.close(fd)

def stat_fields(raw,pid):
    require(type(raw) is bytes and len(raw)<=4096 and raw.startswith(str(pid).encode()+b' ('))
    fields=raw.rsplit(b')',1)[1].split()
    require(len(fields)>=20 and len(fields[0])==1 and fields[0] in b'R S D Z T t X x K W P I'.split())
    require(fields[1].isdigit() and fields[19].isdigit())
    return dict(state=fields[0].decode('ascii'),ppid=int(fields[1]),start_ticks=int(fields[19]))

def owned_stat(child):
    """Fixed original PID only, directory FD + before/after path identity.

    Records process exit and path retention separately. Z is never an absence
    result. No process scan, adoption, signal or reaping is performed here.
    """
    require(type(child) is dict and type(child['pid']) is int and child['pid']>1
        and type(child['start_ticks']) is int and child['start_ticks']>0)
    path=Path('/proc')/str(child['pid'])
    try:fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    except FileNotFoundError:return dict(path_absent=True,original_present=False,raw=[])
    try:
        before=os.fstat(fd);raw=[]
        for _ in range(2):
            item=os.open('stat',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
            try:data=os.read(item,4097)
            finally:os.close(item)
            value=stat_fields(data,child['pid'])
            raw.append(dict(**value,sha256=sha(data),base64=base64.b64encode(data).decode()))
        after=os.fstat(fd);current=path.lstat()
        require(stat.S_ISDIR(before.st_mode) and
            (before.st_dev,before.st_ino)==(after.st_dev,after.st_ino)==(current.st_dev,current.st_ino)
            and raw[0]['start_ticks']==raw[1]['start_ticks'])
        return dict(path_absent=False,original_present=raw[0]['start_ticks']==child['start_ticks'],
            directory_identity=dict(device=before.st_dev,inode=before.st_ino),raw=raw)
    finally:os.close(fd)

def pidfd_events(fd):
    require(type(fd) is int and fd>=0)
    poll=select.poll();mask=select.POLLIN|select.POLLHUP|select.POLLERR|select.POLLNVAL
    poll.register(fd,mask);rows=poll.poll(0)
    require(all(type(item) is tuple and len(item)==2 and item[0]==fd and type(item[1]) is int
        and not item[1]&~mask for item in rows))
    return dict(events=[item[1] for item in rows],
        exit_readable=any(item[1]&select.POLLIN for item in rows),
        invalid=any(item[1]&(select.POLLERR|select.POLLNVAL) for item in rows))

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

def positive_records(launch):
    outer_raw=read(ROOT/'launch-result.json');outer=parsed(outer_raw);pin=sha(read(CONFIG))
    require(outer['format']=='protected-expense-observation/3' and outer['registration_sha256']==pin
      and outer['operation_id']==launch['operation_id'] and outer['state']=='process_observed'
      and outer['controller_completed'] is True and outer['all_six_cases_stopped'] is True
      and outer['input_hashes_unchanged'] is True and outer['cleanup_errors']==[] and outer['failure'] is None
      and outer['engineering_accepted'] is False and outer['source_stop_verified'] is False
      and outer['execution_admitted'] is False and set(outer['case_domain_sha256'])==set(IDS))
    raw=read(OUTPUT/'expense-check/result.json');report=parsed(raw)
    require(outer['checker_result_sha256']==sha(raw) and report['manifest_sha256']==launch['input_manifest_sha256']
      and report['format']=='expense-check-result/3' and report['registration_sha256']==pin
      and report['status']=='observed' and type(report['total']) is int and report['total']==6
      and type(report['passed']) is int and report['passed']==0
      and report['engineering_accepted'] is False and tuple(c['case_id'] for c in report['cases'])==IDS)
    probes=[]
    for row in report['cases']:
        require(row['status']=='failed')  # A containment subject is NOT the expense implementation.
        folder=OUTPUT/'expense-check'/row['case_id'];terminal=parsed(read(folder/'terminal.json'))
        require(canonical(row)==canonical(terminal))
        domain_raw=read(folder/'domain.json');domain=parsed(domain_raw)
        require(sha(domain_raw)==row['domain_sha256']==outer['case_domain_sha256'][row['case_id']])
        streams={n:read(folder/('bwrap-status' if n=='status' else n)) for n in ('stdout','stderr','status')}
        child=validate_domain(domain,read(folder/'namespace-observed.json'),read(folder/'release-intent.json'),streams,
          pin=pin,operation_id=launch['operation_id']+':'+row['case_id'],case_id=row['case_id'],release_frame=RELEASE,parse=parsed,expected_version='3',guardian_records={n:read(folder/n,16384) for n in GUARD_FILES},expires_at=launch['expires_at'])
        process=row['process']
        require(process['eof'] is True and process['reaped'] is True and type(process['exit_code']) is int
          and process['exit_code']==0 and process['stop_reason'] is None and process['cleanup_errors']==[]
          and process['output_limit_exceeded'] is False and process['timed_out'] is False and original_absent(child))
        require(row['stdout_sha256']==sha(streams['stdout']) and row['stdout_size']==len(streams['stdout'])
          and row['stderr_sha256']==sha(streams['stderr']) and row['stderr_size']==len(streams['stderr'])
          and row['bwrap_status_sha256']==sha(streams['status']) and streams['stderr']==b''
          and parsed(streams['status'].splitlines()[-1])=={'exit-code':0})
        intent=parsed(read(folder/'intent.json'));args=intent['argv']
        gate_fd=int(args[args.index('--sync-fd')+1]);status_fd=int(args[args.index('--json-status-fd')+1])
        input_pin=sha(read(folder/'input.csv'))
        require(intent==dict(format='expense-case-intent/3',operation_id=launch['operation_id']+':'+row['case_id'],
          registration_sha256=pin,argv=command(CAPTURES/launch['capture_relative_path']/'inputs',folder,
            gate_fd,status_fd,PROBE_SHA,input_pin,LAUNCHER,launch['expires_at']),input_sha256=input_pin,state='attempted'))
        require(row['output_sha256']==sha(read(folder/'output.raw'))==sha(read(folder/'work/output.json')))
        probe=parsed(streams['stdout']);require(probe['format']=='protected-checker-case-canary/2' and probe['passed'] is True
          and type(probe['checks']) is dict and set(probe['checks'])=={
            'uid','cwd','environment','only_namespace_init_and_self','no_inherited_extra_fd','fixed_public_gate_only',
            *('excluded_'+str(i) for i in (0,1,2,4,5,6)),
            'readonly_0','readonly_1','unchanged_0','unchanged_1','private_tmp_writable','no_network','descendant_marker_started'}
          and all(type(v) is bool and v for v in probe['checks'].values())
          and probe['observations']['subject_sha256']==PROBE_SHA
          and probe['observations']['case_input_sha256']==input_pin
          and probe['observations']['public_gate']['sha256']==launch['launcher_sha256']
          and probe['observations']['public_gate']['size']==len(read(LAUNCHER))
          and type(probe['observations']['pid']) is int and probe['observations']['pid']==1
          and probe['observations']['visible_pids']==[1] and probe['observations']['open_fds']==[0,1,2])
        probes.append(dict(case_id=row['case_id'],stdout_sha256=sha(streams['stdout']),
          domain_sha256=sha(domain_raw),business_status=row['status'],original_case_init_absent=True))
    return probes

STATIC={'/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/intent.json': {'size': 2637, 'sha256': '0c62a8e95add190289c0bfa64cfbf08e5e9efd7a7216f3d36dd7eff7dcb96ff5'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/result.json': {'size': 1594, 'sha256': '0b2b259d0b0b954cb50e4b439a9555a065cd831bead7fe879b1e4c9acfb53550'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/files.json': {'size': 3840, 'sha256': '5c7874d510d52e9cbe1a8f4109be4be3c0be8a18fe41edea96b58ff82b14512e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stderr.log': {'size': 0, 'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launches.json': {'size': 21, 'sha256': 'c04a8470c0daa0bcddcf5afc43e3a6e30403cbb6678e09997cded015fff35a58'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-review.json': {'size': 23, 'sha256': 'ad831e65fd0a42f8fff99bd01d79f2e97b1fb7eca6125855bbd2b22b507af300'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/preservation.json': {'size': 830, 'sha256': '6abc60acceba8e443a36156a5c23a9f57bf7363c6ead968df3708e3f349c4119'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stdout.log': {'size': 45, 'sha256': '6aee6f7c88e0c24cff6d089f4dc42a23ac60ce1784b242d795c280aeebb044e1'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/flow.json': {'size': 79, 'sha256': 'd8bd4cc4454290f871b7532875ca397183ef4f431b26a05d1a02d799dd39689e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/claim-receipt.json': {'size': 373, 'sha256': '672001e0d2cabf975e971798fadfebf4f36bc2e3f91b28dad3642a0a680e895a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/preservation-commit.json': {'size': 1045, 'sha256': '8867b6b82874d2920282272535753429c1c89389775fdfd94027f646e1bb6bfd'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-config.json': {'size': 23, 'sha256': 'ddfc1a3c8799342887f6e33af2b66f45586f555a3af9f292fbde76de0a88d16e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/prepare-receipt.json': {'size': 268, 'sha256': '5051638b781a35d50c99ffe729d2f43e1c42ee85b13f0f3faebc38c0072fe2ff'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/invocation-record.json': {'size': 1313, 'sha256': 'b162ad30550f00e18120bbfb4cab73095c74db2130ebc3ffd9701f0cf0fff5af'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/invocation.json': {'size': 1246, 'sha256': '28a0d206a34e0b1a79c15804024688f10ea16e2430c08d1c3019318d343d4bdc'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stdin.txt': {'size': 967, 'sha256': '5ea5fc544fa94cab35f34ac2318160c48bc5991c41005480b021e5d3ffd0d249'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-operations.json': {'size': 317, 'sha256': '48ca3e0554e25b2f62efdd1d91410265204bb1a58eddddec5dc4380d720b79f1'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/manifest.json': {'size': 1958, 'sha256': 'd3c2eaf0091776a05d436852593df18cbd44088e4f19b60b4f85617cea8e4f3f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/data/expense_summary.py': {'size': 7144, 'sha256': '292158d50e7393172cc082a73cb9dc2557aa5a2f8d259f8ec330134bf6f57b90'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/data/src/base.txt': {'size': 16, 'sha256': '6230eb8e0eb0a06b035f26e412c5c897572c305dd16ff36c79cc4edf88dc75d7'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/joined.json': {'size': 31, 'sha256': '4e963a7679850a6e4e0f93b4308dbdd64b0480c70c89e73f3ec50818cc22f99a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/fork-intent.json': {'size': 36, 'sha256': '00171695566b212c1defadab8f539e870893c7e0ac18a5496019ba0dc164f2c4'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/empty-observed.json': {'size': 39, 'sha256': 'eab9bd0f4b0cf049b9f5e87cd1dcd3275d7bd16bcf340757252e21b60237af79'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/limits-intent.json': {'size': 38, 'sha256': 'c874853427ea9c4c92bdf811a711ac10ffce8f186bcd372ac6a8be118949156c'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/domain-intent.json': {'size': 38, 'sha256': 'c097b3467136bfd8a0cae031a178e271135a1609b81af483d11406561481cc4c'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/limits-observed.json': {'size': 40, 'sha256': '87c3a6079f7860d6dd79bf125b446bc26a3a93bd59fc120a9661ae69670aad57'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/join-intent.json': {'size': 36, 'sha256': 'f951cdf39594fa682eb1ddd64ebc37eaf719aca54ac6811b373feadd27fc9502'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/remove-intent.json': {'size': 38, 'sha256': 'dc238e043171dbcbe9ad74d2f93f0dec67833c98c988d3ceed6bd7c49383fe1a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/release-intent.json': {'size': 39, 'sha256': '701216db9c4031b0800e15ff62b782e288b4f2d1b42a2fd43627fa7025b44794'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/domain-created.json': {'size': 39, 'sha256': '267be367db02a9f6a3f918b79047ebcd04cb4063d22e6409f52f626017a174e2'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/stop-intent.json': {'size': 36, 'sha256': 'a6697fdb12154d44c12318f197a5f9e7a6aef5818354317fef8bf3ea13ba949d'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/removed.json': {'size': 32, 'sha256': '5680dd9897994a941ad1c4db8f9a770162180cac3d168c42f81a806a4a477c52'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/checkpoint-record.json': {'size': 1674, 'sha256': 'c0133e9be3e360b29bf41b0127151209f6fa2ab70fc7257fff84995a2f8d9ad4'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/checkpoint.json': {'size': 1958, 'sha256': 'd3c2eaf0091776a05d436852593df18cbd44088e4f19b60b4f85617cea8e4f3f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/binding.json': {'size': 10179, 'sha256': '3c095b9e39caace8dead0fda081230a11b7845eadb9eb72e0be0ffdaee71e8cb'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/expense-check.json': {'size': 1447, 'sha256': 'a112290e200a280dbb0555a52365b8412fd70f67edab501f5890153f11548bde'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/domain-review.json': {'size': 40, 'sha256': '9911dbcb30c4e252fdfb10c1dd03121a09fa980e45294c8e8b9378c6405f33da'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/acceptance-cases.json': {'size': 1352, 'sha256': 'ff1a764b547f1a0c80fe5b318d5156b2675446298cc104a8a0166da099a909ff'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/source-receipt.json': {'size': 924, 'sha256': 'eabb131047d11fd0cc46214a595e7965ad18ae5af15d03d6814cce6ca2a68df2'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/subject/expense_summary.py': {'size': 7144, 'sha256': '292158d50e7393172cc082a73cb9dc2557aa5a2f8d259f8ec330134bf6f57b90'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/control/expense_checker.py': {'size': 24929, 'sha256': 'ddcdc61981200a743cc10f7648bf0c5389fe61a8d3e139aadd4499281c976c25'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/control/expense_checker_single.py': {'size': 38801, 'sha256': '2a950ff179cd77afc31443b4416af92cd00b3da9144d83803d35591a7ca2941f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208/control/checker-launcher.py': {'size': 24980, 'sha256': '16ba584ce1e44d6ed28ee6a95c666b98d0f9ad2ae63191f7ac834132f78c363b'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/intent.json': {'size': 2637, 'sha256': '0c62a8e95add190289c0bfa64cfbf08e5e9efd7a7216f3d36dd7eff7dcb96ff5'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/result.json': {'size': 1594, 'sha256': '0b2b259d0b0b954cb50e4b439a9555a065cd831bead7fe879b1e4c9acfb53550'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/files.json': {'size': 3840, 'sha256': '5c7874d510d52e9cbe1a8f4109be4be3c0be8a18fe41edea96b58ff82b14512e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stderr.log': {'size': 0, 'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launches.json': {'size': 21, 'sha256': 'c04a8470c0daa0bcddcf5afc43e3a6e30403cbb6678e09997cded015fff35a58'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-review.json': {'size': 23, 'sha256': 'ad831e65fd0a42f8fff99bd01d79f2e97b1fb7eca6125855bbd2b22b507af300'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/preservation.json': {'size': 830, 'sha256': '6abc60acceba8e443a36156a5c23a9f57bf7363c6ead968df3708e3f349c4119'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stdout.log': {'size': 45, 'sha256': '6aee6f7c88e0c24cff6d089f4dc42a23ac60ce1784b242d795c280aeebb044e1'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/flow.json': {'size': 79, 'sha256': 'd8bd4cc4454290f871b7532875ca397183ef4f431b26a05d1a02d799dd39689e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/claim-receipt.json': {'size': 373, 'sha256': '672001e0d2cabf975e971798fadfebf4f36bc2e3f91b28dad3642a0a680e895a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/preservation-commit.json': {'size': 1045, 'sha256': '8867b6b82874d2920282272535753429c1c89389775fdfd94027f646e1bb6bfd'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-config.json': {'size': 23, 'sha256': 'ddfc1a3c8799342887f6e33af2b66f45586f555a3af9f292fbde76de0a88d16e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/prepare-receipt.json': {'size': 268, 'sha256': '5051638b781a35d50c99ffe729d2f43e1c42ee85b13f0f3faebc38c0072fe2ff'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/invocation-record.json': {'size': 1313, 'sha256': 'b162ad30550f00e18120bbfb4cab73095c74db2130ebc3ffd9701f0cf0fff5af'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/invocation.json': {'size': 1246, 'sha256': '28a0d206a34e0b1a79c15804024688f10ea16e2430c08d1c3019318d343d4bdc'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stdin.txt': {'size': 967, 'sha256': '5ea5fc544fa94cab35f34ac2318160c48bc5991c41005480b021e5d3ffd0d249'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-operations.json': {'size': 317, 'sha256': '48ca3e0554e25b2f62efdd1d91410265204bb1a58eddddec5dc4380d720b79f1'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/manifest.json': {'size': 1958, 'sha256': 'd3c2eaf0091776a05d436852593df18cbd44088e4f19b60b4f85617cea8e4f3f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/data/expense_summary.py': {'size': 7144, 'sha256': '292158d50e7393172cc082a73cb9dc2557aa5a2f8d259f8ec330134bf6f57b90'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/data/src/base.txt': {'size': 16, 'sha256': '6230eb8e0eb0a06b035f26e412c5c897572c305dd16ff36c79cc4edf88dc75d7'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/joined.json': {'size': 31, 'sha256': '4e963a7679850a6e4e0f93b4308dbdd64b0480c70c89e73f3ec50818cc22f99a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/fork-intent.json': {'size': 36, 'sha256': '00171695566b212c1defadab8f539e870893c7e0ac18a5496019ba0dc164f2c4'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/empty-observed.json': {'size': 39, 'sha256': 'eab9bd0f4b0cf049b9f5e87cd1dcd3275d7bd16bcf340757252e21b60237af79'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/limits-intent.json': {'size': 38, 'sha256': 'c874853427ea9c4c92bdf811a711ac10ffce8f186bcd372ac6a8be118949156c'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/domain-intent.json': {'size': 38, 'sha256': 'c097b3467136bfd8a0cae031a178e271135a1609b81af483d11406561481cc4c'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/limits-observed.json': {'size': 40, 'sha256': '87c3a6079f7860d6dd79bf125b446bc26a3a93bd59fc120a9661ae69670aad57'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/join-intent.json': {'size': 36, 'sha256': 'f951cdf39594fa682eb1ddd64ebc37eaf719aca54ac6811b373feadd27fc9502'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/remove-intent.json': {'size': 38, 'sha256': 'dc238e043171dbcbe9ad74d2f93f0dec67833c98c988d3ceed6bd7c49383fe1a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/release-intent.json': {'size': 39, 'sha256': '701216db9c4031b0800e15ff62b782e288b4f2d1b42a2fd43627fa7025b44794'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/domain-created.json': {'size': 39, 'sha256': '267be367db02a9f6a3f918b79047ebcd04cb4063d22e6409f52f626017a174e2'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/stop-intent.json': {'size': 36, 'sha256': 'a6697fdb12154d44c12318f197a5f9e7a6aef5818354317fef8bf3ea13ba949d'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/removed.json': {'size': 32, 'sha256': '5680dd9897994a941ad1c4db8f9a770162180cac3d168c42f81a806a4a477c52'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/checkpoint-record.json': {'size': 1674, 'sha256': 'c0133e9be3e360b29bf41b0127151209f6fa2ab70fc7257fff84995a2f8d9ad4'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/checkpoint.json': {'size': 1958, 'sha256': 'd3c2eaf0091776a05d436852593df18cbd44088e4f19b60b4f85617cea8e4f3f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/binding.json': {'size': 10179, 'sha256': '3c095b9e39caace8dead0fda081230a11b7845eadb9eb72e0be0ffdaee71e8cb'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/expense-check.json': {'size': 1447, 'sha256': 'a112290e200a280dbb0555a52365b8412fd70f67edab501f5890153f11548bde'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/domain-review.json': {'size': 40, 'sha256': '9911dbcb30c4e252fdfb10c1dd03121a09fa980e45294c8e8b9378c6405f33da'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/acceptance-cases.json': {'size': 1352, 'sha256': 'ff1a764b547f1a0c80fe5b318d5156b2675446298cc104a8a0166da099a909ff'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/source-receipt.json': {'size': 924, 'sha256': 'eabb131047d11fd0cc46214a595e7965ad18ae5af15d03d6814cce6ca2a68df2'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/subject/expense_summary.py': {'size': 7144, 'sha256': '292158d50e7393172cc082a73cb9dc2557aa5a2f8d259f8ec330134bf6f57b90'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/control/expense_checker.py': {'size': 24929, 'sha256': 'ddcdc61981200a743cc10f7648bf0c5389fe61a8d3e139aadd4499281c976c25'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/control/expense_checker_single.py': {'size': 38801, 'sha256': '2a950ff179cd77afc31443b4416af92cd00b3da9144d83803d35591a7ca2941f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-parent-death-20261208/control/checker-launcher.py': {'size': 24984, 'sha256': '838a22c1e53c27674f2d91ab77cd12ba6c5aed8de45ea770ea5322de89b5ef40'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/intent.json': {'size': 2637, 'sha256': '0c62a8e95add190289c0bfa64cfbf08e5e9efd7a7216f3d36dd7eff7dcb96ff5'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/result.json': {'size': 1594, 'sha256': '0b2b259d0b0b954cb50e4b439a9555a065cd831bead7fe879b1e4c9acfb53550'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/files.json': {'size': 3840, 'sha256': '5c7874d510d52e9cbe1a8f4109be4be3c0be8a18fe41edea96b58ff82b14512e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stderr.log': {'size': 0, 'sha256': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launches.json': {'size': 21, 'sha256': 'c04a8470c0daa0bcddcf5afc43e3a6e30403cbb6678e09997cded015fff35a58'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-review.json': {'size': 23, 'sha256': 'ad831e65fd0a42f8fff99bd01d79f2e97b1fb7eca6125855bbd2b22b507af300'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/preservation.json': {'size': 830, 'sha256': '6abc60acceba8e443a36156a5c23a9f57bf7363c6ead968df3708e3f349c4119'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stdout.log': {'size': 45, 'sha256': '6aee6f7c88e0c24cff6d089f4dc42a23ac60ce1784b242d795c280aeebb044e1'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/flow.json': {'size': 79, 'sha256': 'd8bd4cc4454290f871b7532875ca397183ef4f431b26a05d1a02d799dd39689e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/claim-receipt.json': {'size': 373, 'sha256': '672001e0d2cabf975e971798fadfebf4f36bc2e3f91b28dad3642a0a680e895a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/preservation-commit.json': {'size': 1045, 'sha256': '8867b6b82874d2920282272535753429c1c89389775fdfd94027f646e1bb6bfd'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-config.json': {'size': 23, 'sha256': 'ddfc1a3c8799342887f6e33af2b66f45586f555a3af9f292fbde76de0a88d16e'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/prepare-receipt.json': {'size': 268, 'sha256': '5051638b781a35d50c99ffe729d2f43e1c42ee85b13f0f3faebc38c0072fe2ff'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/invocation-record.json': {'size': 1313, 'sha256': 'b162ad30550f00e18120bbfb4cab73095c74db2130ebc3ffd9701f0cf0fff5af'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/invocation.json': {'size': 1246, 'sha256': '28a0d206a34e0b1a79c15804024688f10ea16e2430c08d1c3019318d343d4bdc'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/stdin.txt': {'size': 967, 'sha256': '5ea5fc544fa94cab35f34ac2318160c48bc5991c41005480b021e5d3ffd0d249'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/launch-operations.json': {'size': 317, 'sha256': '48ca3e0554e25b2f62efdd1d91410265204bb1a58eddddec5dc4380d720b79f1'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/manifest.json': {'size': 1958, 'sha256': 'd3c2eaf0091776a05d436852593df18cbd44088e4f19b60b4f85617cea8e4f3f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/data/expense_summary.py': {'size': 7144, 'sha256': '292158d50e7393172cc082a73cb9dc2557aa5a2f8d259f8ec330134bf6f57b90'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/checkpoint/data/src/base.txt': {'size': 16, 'sha256': '6230eb8e0eb0a06b035f26e412c5c897572c305dd16ff36c79cc4edf88dc75d7'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/joined.json': {'size': 31, 'sha256': '4e963a7679850a6e4e0f93b4308dbdd64b0480c70c89e73f3ec50818cc22f99a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/fork-intent.json': {'size': 36, 'sha256': '00171695566b212c1defadab8f539e870893c7e0ac18a5496019ba0dc164f2c4'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/empty-observed.json': {'size': 39, 'sha256': 'eab9bd0f4b0cf049b9f5e87cd1dcd3275d7bd16bcf340757252e21b60237af79'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/limits-intent.json': {'size': 38, 'sha256': 'c874853427ea9c4c92bdf811a711ac10ffce8f186bcd372ac6a8be118949156c'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/domain-intent.json': {'size': 38, 'sha256': 'c097b3467136bfd8a0cae031a178e271135a1609b81af483d11406561481cc4c'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/limits-observed.json': {'size': 40, 'sha256': '87c3a6079f7860d6dd79bf125b446bc26a3a93bd59fc120a9661ae69670aad57'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/join-intent.json': {'size': 36, 'sha256': 'f951cdf39594fa682eb1ddd64ebc37eaf719aca54ac6811b373feadd27fc9502'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/remove-intent.json': {'size': 38, 'sha256': 'dc238e043171dbcbe9ad74d2f93f0dec67833c98c988d3ceed6bd7c49383fe1a'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/release-intent.json': {'size': 39, 'sha256': '701216db9c4031b0800e15ff62b782e288b4f2d1b42a2fd43627fa7025b44794'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/domain-created.json': {'size': 39, 'sha256': '267be367db02a9f6a3f918b79047ebcd04cb4063d22e6409f52f626017a174e2'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/stop-intent.json': {'size': 36, 'sha256': 'a6697fdb12154d44c12318f197a5f9e7a6aef5818354317fef8bf3ea13ba949d'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/provenance/domain/removed.json': {'size': 32, 'sha256': '5680dd9897994a941ad1c4db8f9a770162180cac3d168c42f81a806a4a477c52'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/checkpoint-record.json': {'size': 1674, 'sha256': 'c0133e9be3e360b29bf41b0127151209f6fa2ab70fc7257fff84995a2f8d9ad4'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/checkpoint.json': {'size': 1958, 'sha256': 'd3c2eaf0091776a05d436852593df18cbd44088e4f19b60b4f85617cea8e4f3f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/binding.json': {'size': 10179, 'sha256': '3c095b9e39caace8dead0fda081230a11b7845eadb9eb72e0be0ffdaee71e8cb'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/expense-check.json': {'size': 1447, 'sha256': 'a112290e200a280dbb0555a52365b8412fd70f67edab501f5890153f11548bde'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/domain-review.json': {'size': 40, 'sha256': '9911dbcb30c4e252fdfb10c1dd03121a09fa980e45294c8e8b9378c6405f33da'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/acceptance-cases.json': {'size': 1352, 'sha256': 'ff1a764b547f1a0c80fe5b318d5156b2675446298cc104a8a0166da099a909ff'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/source-receipt.json': {'size': 924, 'sha256': 'eabb131047d11fd0cc46214a595e7965ad18ae5af15d03d6814cce6ca2a68df2'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/captures/capture-ec82d8c8bbb4eafac4368abaa655fc81b50cb4d652e555543da57647c32831c5/inputs/subject/expense_summary.py': {'size': 7144, 'sha256': '292158d50e7393172cc082a73cb9dc2557aa5a2f8d259f8ec330134bf6f57b90'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/control/expense_checker.py': {'size': 24929, 'sha256': 'ddcdc61981200a743cc10f7648bf0c5389fe61a8d3e139aadd4499281c976c25'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/control/expense_checker_single.py': {'size': 38801, 'sha256': '2a950ff179cd77afc31443b4416af92cd00b3da9144d83803d35591a7ca2941f'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-positive-20261208/control/checker-launcher.py': {'size': 24980, 'sha256': '57bc16eb2a588ca9e6381b5f82368bbdac302053ae97272a7df9a888ba167219'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-manager-20261208/control/runtime-inventory.json': {'size': 580839, 'sha256': 'aca05f10c8b18bd3d3c903ea04f49cf68f69aa95309069d39762772af204cede'}, '/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-manager-20261208/control/gate-eof.py': {'size': 6104, 'sha256': '764794ec3aaff770eb5a44906c0546997fc5c8b11308405c26c306e3e5ff210b'}}


def fixed_slot(slot):
    global ROOT,CONTROL,LAUNCHER,CHECKER,SINGLE,CONFIG,REVIEW,CAPTURES,OUTPUT,RECORDS
    require(type(slot) is str and slot in ROOTS)
    ROOT=Path(ROOTS[slot]);CONTROL=ROOT/'control';LAUNCHER=CONTROL/'checker-launcher.py'
    CHECKER=CONTROL/'expense_checker.py';SINGLE=CONTROL/'expense_checker_single.py'
    CONFIG=CONTROL/'launch.json';REVIEW=CONTROL/'checker-review.json'
    CAPTURES=ROOT/'captures';OUTPUT=ROOT/'output';RECORDS=ROOT/'records'


def manager_inputs(slot,pin):
    fixed_slot(slot)
    require(sys.platform=='linux' and os.getuid()==os.geteuid()==1000 and type(pin) is str and HASH.fullmatch(pin))
    for p in (BASE,BASE/'control',BASE/'runs'):directory(p,True)
    raw=read(BASE/'control'/(slot+'.json'));require(sha(raw)==pin);cfg=parsed(raw)
    fields={'format','slot','scope','manager_sha256','launch_config_sha256','external_review_sha256',
        'runtime_inventory_sha256','gate_harness_sha256','failed_parent_sha256','result110_sha256','created_at','expires_at'}
    require(type(cfg) is dict and set(cfg)==fields and cfg['format']=='guardian-canary-registration/1'
        and cfg['slot']==slot and cfg['scope']=='new-r3-source-change-validation-not-old-retry'
        and cfg['failed_parent_sha256']==FAILED_PARENT_SHA and cfg['result110_sha256']==RESULT110_SHA)
    require(all(type(cfg[k]) is str and HASH.fullmatch(cfg[k]) for k in fields if k.endswith('_sha256')))
    created=timestamp(cfg['created_at']);expiry=timestamp(cfg['expires_at'])
    require(0<expiry-created<=180 and created<=time.time()<expiry and sha(read(MANAGER))==cfg['manager_sha256'])
    review_raw=read(BASE/'control/external-review.json');review=parsed(review_raw)
    require(sha(review_raw)==cfg['external_review_sha256'] and review['decision']=='GO_EXACT_GUARDIAN_CANARY_DOMAIN'
        and review['manager_sha256']==cfg['manager_sha256'] and review['single_sha256']==SINGLE_SHA
        and review['gate_harness_sha256']==cfg['gate_harness_sha256'] and review['slots']==list(ROOTS)
        and review['old_unknowns_preserved'] is True and review['runtime_inventory_sha256']==cfg['runtime_inventory_sha256'])
    inventory_raw=read(BASE/'control/runtime-inventory.json',8*LIMIT)
    require(sha(inventory_raw)==cfg['runtime_inventory_sha256'] and parsed(inventory_raw)==runtime_inventory())
    launch,inputs,frozen=load(cfg['launch_config_sha256'])
    for name,expected in STATIC.items():
        data=read(Path(name));require(len(data)==expected['size'] and sha(data)==expected['sha256']);frozen[Path(name)]=data
    sentinel=Path('/home/ubuntu/.local/state/v4-setup/protected-checker-single-canary-20261207/host-marker')
    public=b'public owned protected-checker exclusion sentinel; not a credential\n'
    require(read(sentinel)==public)
    frozen[sentinel]=public
    require(not Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-checker-20261207').exists())
    require(launch['format']=='protected-expense-launch/3' and launch['single_sha256']==SINGLE_SHA
        and launch['launcher_sha256']==VARIANTS[slot] and launch['checker_sha256']==CHECKER_SHA
        and launch['inputs_sha256']['subject/expense_summary.py']==PROBE_SHA
        and launch['review_sha256']==cfg['external_review_sha256']
        and launch['created_at']==cfg['created_at'] and launch['expires_at']==cfg['expires_at'])
    gate=BASE/'control/gate-eof.py';gate_raw=read(gate);require(sha(gate_raw)==cfg['gate_harness_sha256'])
    frozen.update({BASE/'control'/(slot+'.json'):raw,BASE/'control/external-review.json':review_raw,
        BASE/'control/runtime-inventory.json':inventory_raw,MANAGER:read(MANAGER),gate:gate_raw})
    return cfg,launch,inputs,frozen


def same(a,b):return canonical(a)==canonical(b)


def process_identity(pid):
    require(type(pid) is int and pid>1)
    start=proc_start(pid);ns=os.stat('/proc/'+str(pid)+'/ns/pid')
    value=dict(pid=pid,start_ticks=start,pid_namespace=dict(device=ns.st_dev,inode=ns.st_ino))
    fd=os.pidfd_open(pid,0)
    try:require(proc_start(pid)==start and not pidfd_events(fd)['exit_readable']);return value,fd
    except BaseException:os.close(fd);raise


def observe_guardian_fds(guardian,parent,child,case_root):
    """Read exactly our retained guardian /proc FD table; never host scan.

    After its ready-pipe closure there must be precisely two bound pidfds and
    one descriptor for this original protected record directory. No pipes,
    sockets, stdio, gate, Store, config or credentials are allowed to remain.
    """
    pid=guardian['pid'];require(proc_start(pid)==guardian['start_ticks'])
    root=Path('/proc')/str(pid)/'fd';names=sorted(p.name for p in root.iterdir())
    require(len(names)==3 and all(n.isdigit() for n in names))
    rows=[];targets=[];directory_count=0
    expected=directory(case_root,True)
    for name in names:
        link=os.readlink(root/name)
        raw=proc_bytes(Path('/proc')/str(pid)/'fdinfo'/name,4096)
        row=dict(fd=int(name),link=link,fdinfo_base64=base64.b64encode(raw).decode(),fdinfo_sha256=sha(raw))
        if link=='anon_inode:[pidfd]':
            lines=raw.decode('ascii').splitlines();matches=[v for v in lines if v.startswith('Pid:')]
            require(len(matches)==1 and re.fullmatch(r'Pid:\s+[0-9]+',matches[0]))
            target=int(matches[0].split()[1]);require(target in (parent['pid'],child['pid']))
            targets.append(target);row['target_pid']=target
        else:
            require(link==str(case_root));info=(root/name).stat()
            require(stat.S_ISDIR(info.st_mode) and (info.st_dev,info.st_ino)==expected)
            row['directory_identity']=list(expected);directory_count+=1
        rows.append(row)
    require(sorted(targets)==sorted([parent['pid'],child['pid']]) and directory_count==1
        and sorted(p.name for p in root.iterdir())==names and proc_start(pid)==guardian['start_ticks'])
    return dict(observed_monotonic_ns=time.monotonic_ns(),guardian=guardian,entries=rows)


def observe_case(case_root,parent,parentfd,launch,registration):
    raws={n:read(case_root/n,16384) for n in GUARD_FILES[:4]}
    intent=parsed(raws['guardian-intent.json']);observed=parsed(raws['guardian-observed.json'])
    namespace_raw=read(case_root/'namespace-observed.json');child=parsed(namespace_raw)
    require(intent['registration_sha256']==registration and intent['operation_id']==launch['operation_id']+':'+case_root.name
        and intent['case_id']==case_root.name and intent['expires_at']==launch['expires_at']
        and same(intent['parent'],parent) and same(intent['child'],child))
    require(type(intent['created_monotonic_ns']) is int and type(intent['deadline_monotonic_ns']) is int
        and 0<intent['deadline_monotonic_ns']-intent['created_monotonic_ns']<=10_000_000_000
        and time.monotonic_ns()<intent['deadline_monotonic_ns'] and not pidfd_events(parentfd)['exit_readable'])
    opened=[]
    try:
        own,fd=process_identity(observed['guardian']['pid']);opened.append(fd)
        require(same(own,observed['guardian']) and same(own['pid_namespace'],parent['pid_namespace'])
            and not same(own['pid_namespace'],child['pid_namespace']))
        actual,childfd=namespace_child(child['pid']);opened.append(childfd);same_original_child(child,actual)
        require(same(parsed(raws['guardian-fork.json']),dict(format='expense-guardian-fork/1',pid=own['pid'],parent=parent,intent_sha256=sha(raws['guardian-intent.json'])))
            and same(parsed(raws['guardian-ready.json']),dict(format='expense-guardian-ready/1',intent_sha256=sha(raws['guardian-intent.json']),guardian=own))
            and same(observed,dict(format='expense-guardian-observed/1',guardian=own,parent=parent,child=child,
                intent_sha256=sha(raws['guardian-intent.json']),ready_sha256=sha(raws['guardian-ready.json']))))
        release_raw=read(case_root/'release-intent.json');release=parsed(release_raw)
        require(same(release,dict(child=child,frame_sha256=sha(b'' if ROOT==Path(ROOTS['gate-eof']) else RELEASE),
            operation_id=intent['operation_id'],registration_sha256=registration,
            guardian_ready_sha256=sha(raws['guardian-ready.json']),guardian_observation_sha256=sha(raws['guardian-observed.json']))))
        fds=observe_guardian_fds(own,parent,child,case_root)
        return dict(parent=parent,child=child,guardian=own,guardian_pidfd=fd,child_pidfd=childfd,
            intent=intent,raw_sha256={n:sha(v) for n,v in raws.items()},fd_observation=fds,
            namespace_sha256=sha(namespace_raw),release_sha256=sha(release_raw),root=str(case_root))
    except BaseException:
        for fd in opened:
            try:os.close(fd)
            except OSError:pass
        raise


def sample(case,parent,parentfd,marker_path=None):
    value=dict(monotonic_ns=time.monotonic_ns(),processes={})
    for label,identity,fd in [('launcher',parent,parentfd),('init',case['child'],case['child_pidfd']),('guardian',case['guardian'],case['guardian_pidfd'])]:
        value['processes'][label]=dict(identity=identity,pidfd=pidfd_events(fd),stat=owned_stat(identity))
    if marker_path is not None:value['marker']=marker(marker_path)
    value['finished_monotonic_ns']=time.monotonic_ns();return value


def require_dead(row):
    require(row['pidfd']['exit_readable'] is True and row['pidfd']['invalid'] is False
        and row['stat']['path_absent'] is True and row['stat']['original_present'] is False)


def parent_death_receipt(case,kill_ns,observed_ns,launch):
    root=Path(case['root']);raws={n:read(root/n,16384) for n in GUARD_FILES}
    require(all(sha(raws[n])==pin for n,pin in case['raw_sha256'].items()))
    result=parsed(raws['guardian-result.json'])
    require(set(result)=={'format','intent_sha256','ready_sha256','reason','signal_attempted','signal_returned','signal_started_monotonic_ns','init_pidfd_exit_observed','failure','exit_code','finished_monotonic_ns'}
        and result['format']=='expense-guardian-result/1'
        and result['intent_sha256']==sha(raws['guardian-intent.json'])
        and result['ready_sha256']==sha(raws['guardian-ready.json']) and result['reason']=='parent_exit'
        and result['signal_attempted'] is True and result['signal_returned'] is True and result['init_pidfd_exit_observed'] is True
        and result['failure'] is None and type(result['exit_code']) is int and result['exit_code']==2
        and type(result['signal_started_monotonic_ns']) is int and type(result['finished_monotonic_ns']) is int
        and kill_ns<=result['signal_started_monotonic_ns']<=result['finished_monotonic_ns']<=observed_ns
        and observed_ns-kill_ns<=500_000_000 and observed_ns<case['intent']['deadline_monotonic_ns'])
    # This emergency receipt is NOT a normal domain/3 or business acceptance.
    require(not (ROOT/'launch-result.json').exists() and not (root/'domain.json').exists())
    return dict(files_sha256={n:sha(v) for n,v in raws.items()},emergency_reason='parent_exit',normal_domain_complete=False,
        guardian_actual_exit_status='not_waitable_by_manager; original parent killed',guardian_path_absence_required=True)


def run(slot,pin):
    cfg,launch,inputs,frozen=manager_inputs(slot,pin)
    expiry=timestamp(cfg['expires_at']);deadline=time.monotonic()+min(90,expiry-time.time())
    folder=BASE/'runs'/slot
    # An existing partial directory is never adopted, retried or removed.
    guard(deadline,expiry);folder.mkdir(mode=0o700)
    save(folder/'intent.json',canonical(dict(format='guardian-canary-intent/1',slot=slot,registration_sha256=pin,registration=cfg,state='attempted')))
    value=dict(format='guardian-canary-result/1',slot=slot,registration_sha256=pin,state='unknown',passed=False,
        automatic_pass=False,cleanup_intervention=False,cleanup_errors=[],failure=None,case_observations={},
        parent_reaped=False,eof=False,exit_code=None,input_hashes_unchanged=False,engineering_accepted=False,
        execution_admitted=False,old_unknowns_resolved=False)
    process=selector=parentfd=None;parent=None;cases={};streams={'stdout':bytearray(),'stderr':bytearray()}
    rows=[];kill_ns=None;kill_return_ns=None;pair=None;automatic_observed_ns=None
    target_ids=IDS if slot=='positive' else (IDS[0],)
    try:
        argv=[str(PYTHON),'-I','-B','-S',str(BASE/'control/gate-eof.py' if slot=='gate-eof' else LAUNCHER),cfg['launch_config_sha256']]
        save(folder/'process-intent.json',canonical(dict(argv=argv,state='attempted',registration_sha256=pin)))
        guard(deadline,expiry)
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            cwd='/',env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},close_fds=True,start_new_session=True)
        parent,parentfd=process_identity(process.pid);save(folder/'process-observed.json',canonical(parent))
        selector=selectors.DefaultSelector()
        for name in streams:
            f=getattr(process,name);os.set_blocking(f.fileno(),False);selector.register(f,selectors.EVENT_READ,name)
        while selector.get_map() or process.poll() is None or (kill_ns is not None and automatic_observed_ns is None):
            guard(deadline,expiry)
            if kill_ns is not None:death_window(pair,kill_ns,time.monotonic_ns())
            for key,_ in selector.select(.005):
                raw=os.read(key.fd,65536)
                if not raw:selector.unregister(key.fileobj);continue
                require(len(streams[key.data])+len(raw)<=262144);streams[key.data].extend(raw)
            for case_id in target_ids:
                case_root=OUTPUT/'expense-check'/case_id
                trigger=case_root/('gate-observation-ready.json' if slot=='gate-eof' else 'work/output.json')
                if case_id in cases or not trigger.exists() or not (case_root/'release-intent.json').exists():continue
                case=observe_case(case_root,parent,parentfd,launch,cfg['launch_config_sha256']);cases[case_id]=case
                save(folder/(case_id+'-observed.json'),canonical({k:v for k,v in case.items() if not k.endswith('_pidfd')}))
                if slot=='gate-eof':
                    handshake=dict(format='guardian-gate-observed/1',registration_sha256=cfg['launch_config_sha256'],
                        guardian=case['guardian'],child=case['child'],observation_sha256=sha(read(folder/(case_id+'-observed.json'))))
                    guard(deadline,expiry);save(BASE/'runs/gate-eof/manager-observed.json',canonical(handshake))
                if slot=='parent-death':
                    marker_path=case_root/'work/output.json';pair=live_marker_pair(marker_path,deadline,expiry)
                    save(folder/'live-marker-pair.json',canonical(pair));kill_window(pair)
                    save(folder/'kill-parent-intent.json',canonical(dict(parent=parent,signal='SIGKILL',case=case_id,
                        original_marker_pair_sha256=sha(canonical(pair)),registration_sha256=pin)))
                    rows.append(sample(case,parent,parentfd,marker_path));guard(deadline,expiry);kill_window(pair)
                    require(time.monotonic_ns()+1_000_000_000<case['intent']['deadline_monotonic_ns'])
                    kill_ns=time.monotonic_ns();signal.pidfd_send_signal(parentfd,signal.SIGKILL);kill_return_ns=time.monotonic_ns()
                    # Record syscall timing in memory first; no fsync is allowed
                    # to consume the actual automatic-stop observation window.
            if kill_ns is not None:
                case=cases[IDS[0]];row=sample(case,parent,parentfd,Path(case['root'])/'work/output.json')
                require(len(rows)<128);rows.append(row)
                if all(p['pidfd']['exit_readable'] and p['stat']['path_absent'] for p in row['processes'].values()) and not selector.get_map():
                    process.wait(timeout=.01);value['parent_reaped']=True;value['exit_code']=process.returncode
                    for rowp in row['processes'].values():require_dead(rowp)
                    automatic_observed_ns=time.monotonic_ns();death_window(pair,kill_ns,automatic_observed_ns);break
        value['eof']=not selector.get_map()
        if not value['parent_reaped']:
            value['exit_code']=process.wait(timeout=max(.01,deadline-time.monotonic()));value['parent_reaped']=True
        require(value['eof'] and set(cases)==set(target_ids))
        if slot=='parent-death':
            require(kill_ns is not None and automatic_observed_ns is not None and value['exit_code']==-signal.SIGKILL)
            value['parent_death_receipt']=parent_death_receipt(cases[IDS[0]],kill_ns,automatic_observed_ns,launch)
            value['marker_stability']=stopped_markers([Path(cases[IDS[0]]['root'])/'work/output.json'],deadline,expiry)
        else:
            require(value['exit_code']==0)
            for case_id,case in cases.items():
                final=sample(case,parent,parentfd);rows.append(final)
                for label in ('init','guardian'):require_dead(final['processes'][label])
            if slot=='positive':
                value['probes']=positive_records(launch)
                value['marker_stability']=stopped_markers([OUTPUT/'expense-check'/i/'work/output.json' for i in IDS],deadline,expiry)
            else:
                case_root=Path(cases[IDS[0]]['root']);result=parsed(read(case_root/'gate-result.json'))
                require(result['format']=='guardian-gate-eof-result/1' and result['expected_inner_exit_code']==2
                    and result['subject_executed'] is False and result['engineering_accepted'] is False)
                rawstreams={n:read(case_root/('bwrap-status' if n=='status' else n)) for n in ('stdout','stderr','status')}
                validate_domain(parsed(read(case_root/'domain.json')),read(case_root/'namespace-observed.json'),read(case_root/'release-intent.json'),rawstreams,
                    pin=cfg['launch_config_sha256'],operation_id=launch['operation_id']+':'+IDS[0],case_id=IDS[0],release_frame=b'',parse=parsed,
                    expected_version='3',guardian_records={n:read(case_root/n,16384) for n in GUARD_FILES},expires_at=launch['expires_at'])
                require(rawstreams['stdout']==b'' and parsed(rawstreams['status'].splitlines()[-1])=={'exit-code':2}
                    and not list((case_root/'work').iterdir()) and not RECORDS.exists() and not (ROOT/'launch-result.json').exists())
        require(all(read(p,32*LIMIT)==raw for p,raw in frozen.items()))
        require(parsed(frozen[BASE/'control/runtime-inventory.json'])==runtime_inventory())
        guard(deadline,expiry);value['input_hashes_unchanged']=True;value['automatic_pass']=True
    except BaseException as exc:
        value['failure']=dict(type=type(exc).__name__,errno=getattr(exc,'errno',None))
    finally:
        end=time.monotonic()+10
        def error(step,exc):value['cleanup_errors'].append(dict(step=step,type=type(exc).__name__,errno=getattr(exc,'errno',None)))
        # Only retained original pidfds. Cleanup never adopts a PID by scan.
        for case_id,case in cases.items():
            for label,identity,fd in [('init',case['child'],case['child_pidfd']),('guardian',case['guardian'],case['guardian_pidfd'])]:
                try:
                    if not original_absent(identity):
                        value['cleanup_intervention']=True
                        signal.pidfd_send_signal(fd,signal.SIGKILL)
                except BaseException as exc:error('stop-'+case_id+'-'+label,exc)
        if process is not None and not value['parent_reaped']:
            try:
                if process.poll() is None:
                    value['cleanup_intervention']=True
                    if parentfd is not None:signal.pidfd_send_signal(parentfd,signal.SIGKILL)
                    else:process.kill()  # Popen original owned child; never discovered PID.
                value['exit_code']=process.wait(timeout=max(.01,end-time.monotonic()));value['parent_reaped']=True
            except BaseException as exc:error('stop-reap-original-parent',exc)
        for case_id,case in cases.items():
            for label,identity in [('init',case['child']),('guardian',case['guardian'])]:
                try:
                    while not original_absent(identity) and time.monotonic()<end:time.sleep(.01)
                    require(original_absent(identity))
                except BaseException as exc:error('absence-'+case_id+'-'+label,exc)
            for key in ('child_pidfd','guardian_pidfd'):
                try:os.close(case[key])
                except BaseException as exc:error('close-'+case_id+'-'+key,exc)
        if parentfd is not None:
            try:os.close(parentfd)
            except BaseException as exc:error('close-parent-pidfd',exc)
        if selector is not None:
            try:selector.close()
            except BaseException as exc:error('close-selector',exc)
        if process is not None:
            for name in streams:
                try:getattr(process,name).close()
                except BaseException as exc:error('close-'+name,exc)
        value['case_observations']={name:{k:v for k,v in case.items() if not k.endswith('_pidfd')} for name,case in cases.items()}
        value['kill_call_started_ns']=kill_ns;value['kill_call_returned_ns']=kill_return_ns;value['automatic_observed_ns']=automatic_observed_ns
        for name,raw in streams.items():
            try:save(folder/name,bytes(raw))
            except BaseException as exc:error('preserve-'+name,exc)
        try:save(folder/'observations.json',canonical(rows))
        except BaseException as exc:error('preserve-observations',exc)
        if value['cleanup_errors'] or value['cleanup_intervention'] or not value['parent_reaped'] or not value['eof']:value['automatic_pass']=False
        value['passed']=value['automatic_pass'] and value['failure'] is None
        value['state']='observed' if value['passed'] else 'unknown'
        save(folder/'result.json',canonical(value))
    return value


def stop(signum,frame):
    global STOP
    STOP=True


def main():
    require(len(sys.argv)==3 and sys.argv[0]==str(MANAGER))
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,stop)
    result=run(sys.argv[1],sys.argv[2])
    print(json.dumps({k:result[k] for k in ('format','slot','state','passed','engineering_accepted','execution_admitted')}))
    return 0 if result['passed'] else 2


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:raise SystemExit(2)
