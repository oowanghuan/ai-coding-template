"""Fixed parent-death diagnostic manager; SOURCE ONLY.

This is prospective trusted outside code, not a generic executor. Each fixed
slot is exclusive and never reused, even if its original result is unknown.
The one diagnostic launcher differs from production ONLY in its fixed ROOT line.
The same existing checker and single-level gated case commands run an owned public probe,
not model code or the expense task. Business oracle failure is expected.
No Store, grant, provider, SSH, installation, or service action is implemented.
An external exact runtime review and original registrations precede any use.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import select
import signal
import stat
import subprocess
import sys
import time
from datetime import datetime,timezone

BASE=Path('/home/ubuntu/.local/state/v4-setup/protected-checker-parent-death-diagnostic-20261207')
MANAGER=BASE/'control/manager.py'
PYTHON=Path('/usr/bin/python3.14')
BWRAP=Path('/usr/bin/bwrap')
PYTHON_SHA='b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700'
BWRAP_SHA='523da3e7399044be5163aee6f57a77a6bef7454376e28f0a0627920bae1b76b6'
SINGLE_SHA='dcfc53fdb91491e246f043d128dd87574433ef71fb1fdb3b9e50e9e92b0998ed'
PROBE_SHA='292158d50e7393172cc082a73cb9dc2557aa5a2f8d259f8ec330134bf6f57b90'
CORRECTION_ID='parent-death-diagnostics-from-4497e865-20261207'
PREDECESSOR_SHA='a8834e7522e1a9ff5e9e75246446894a34e0f7caa6bef705fdc8d2877cd10c8c'
CHECKER_SHA='ddcdc61981200a743cc10f7648bf0c5389fe61a8d3e139aadd4499281c976c25'
VARIANTS={'parent-death': '262b6f6442c8aa6911ecb445648d3bab08f809803c30667227e3f38ca2a14d49'}
FAILED_PARENT_SHA='4497e8656ad610cd445a98c4196a9510a62e4d9ae07511e40d0bc92c1dc233f2'
IDS=('ordinary_and_negative','decimal_precision','unicode_crlf','empty_table',
 'invalid_amount_preserves_output','invalid_header_no_output')
INPUTS=frozenset(('expense-check.json','subject/expense_summary.py','acceptance-cases.json',
 'source-receipt.json','domain-review.json','checkpoint.json','checkpoint-record.json','binding.json'))
LIBRARIES=(Path('/usr/lib/python3.14'),Path('/usr/lib/x86_64-linux-gnu'))
PUBLIC_MARKER=b'public owned protected-checker exclusion sentinel; not a credential\n'
HASH=re.compile(r'[0-9a-f]{64}\Z')
LIMIT=1048576
RELEASE=b'V4-PROTECTED-CHECKER\n'
STOP=False
# Assigned only from the literal three-slot enum after validating argv.
ROOT=CONTROL=LAUNCHER=CHECKER=SINGLE=CONFIG=REVIEW=CAPTURES=OUTPUT=RECORDS=None

# The following fixed helper source segments are copied verbatim from the
# reviewed production launcher. SOURCE-BINDING records every segment hash.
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
    require(version in ('protected-expense-launch/1','protected-expense-launch/2'))
    if version=='protected-expense-launch/2':fields=fields|{'single_sha256'}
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
    if version=='protected-expense-launch/2':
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

def fixed_slot(slot):
    global ROOT,CONTROL,LAUNCHER,CHECKER,SINGLE,CONFIG,REVIEW,CAPTURES,OUTPUT,RECORDS
    require(type(slot) is str and slot in VARIANTS)
    ROOT=Path('/home/ubuntu/.local/state/v4-setup/protected-checker-parent-death-diagnostic-case-20261207')
    CONTROL=ROOT/'control';LAUNCHER=CONTROL/'checker-launcher.py';CHECKER=CONTROL/'expense_checker.py'
    SINGLE=CONTROL/'expense_checker_single.py'
    CONFIG=CONTROL/'launch.json';REVIEW=CONTROL/'checker-review.json'
    CAPTURES=ROOT/'captures';OUTPUT=ROOT/'output';RECORDS=ROOT/'records'


RUNTIME_LARGE_IDENTITIES = {'/usr/lib/x86_64-linux-gnu/libLLVM.so.21.1': (64512, 1604276, 33188, 0, 1, 138567144, 1773841930000000000, 1785185167399690402), '/usr/lib/x86_64-linux-gnu/libclang-cpp.so.21.1': (64512, 1604325, 33188, 0, 1, 60307904, 1773841930000000000, 1785185169058646607)}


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


def manager_inputs(slot,pin):
    fixed_slot(slot)
    require(sys.platform=='linux' and os.getuid()==os.geteuid()==1000 and HASH.fullmatch(pin))
    for path in (BASE,BASE/'control',BASE/'runs'):directory(path,True)
    path=BASE/'control'/(slot+'.json');raw=read(path);require(sha(raw)==pin);cfg=parsed(raw)
    fields={'format','slot','manager_sha256','launch_config_sha256','external_review_sha256',
      'runtime_inventory_sha256','probe_sha256','created_at','expires_at','correction_id','predecessor_positive_sha256','predecessor_parent_death_sha256'}
    require(type(cfg) is dict and set(cfg)==fields and cfg['format']=='protected-checker-single-canary/2' and cfg['slot']==slot)
    require(all(type(cfg[k]) is str and HASH.fullmatch(cfg[k]) for k in fields if k.endswith('_sha256')))
    require(cfg['correction_id']==CORRECTION_ID and cfg['predecessor_positive_sha256']==PREDECESSOR_SHA
      and cfg['probe_sha256']==PROBE_SHA and cfg['predecessor_parent_death_sha256']==FAILED_PARENT_SHA)
    predecessor=read(BASE/'control/predecessor-parent-death.json')
    require(sha(predecessor)==FAILED_PARENT_SHA)
    expiry=timestamp(cfg['expires_at']);created=timestamp(cfg['created_at'])
    require(0<expiry-created<=180 and created<=time.time()<expiry)
    review=read(BASE/'control/external-review.json')
    inventory=read(BASE/'control/runtime-inventory.json',8*LIMIT)
    require(sha(review)==cfg['external_review_sha256'] and sha(inventory)==cfg['runtime_inventory_sha256'])
    require(sha(read(MANAGER))==cfg['manager_sha256'])
    require(parsed(inventory)==runtime_inventory())
    require(read(BASE/'host-marker')==PUBLIC_MARKER)
    launch,inputs,frozen=load(cfg['launch_config_sha256'])
    require(launch['format']=='protected-expense-launch/2' and launch['single_sha256']==SINGLE_SHA
      and launch['launcher_sha256']==VARIANTS[slot] and launch['checker_sha256']==CHECKER_SHA
      and launch['inputs_sha256']['subject/expense_summary.py']==cfg['probe_sha256']
      and created>=timestamp(launch['created_at']) and expiry<=timestamp(launch['expires_at']))
    frozen.update({path:raw,BASE/'control/predecessor-parent-death.json':predecessor,BASE/'control/external-review.json':review,
       BASE/'control/runtime-inventory.json':inventory,MANAGER:read(MANAGER),BASE/'host-marker':PUBLIC_MARKER})
    return cfg,launch,inputs,frozen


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


def positive_records(launch):
    outer_raw=read(ROOT/'launch-result.json');outer=parsed(outer_raw);pin=sha(read(CONFIG))
    require(outer['format']=='protected-expense-observation/2' and outer['registration_sha256']==pin
      and outer['operation_id']==launch['operation_id'] and outer['state']=='process_observed'
      and outer['controller_completed'] is True and outer['all_six_cases_stopped'] is True
      and outer['input_hashes_unchanged'] is True and outer['cleanup_errors']==[] and outer['failure'] is None
      and outer['engineering_accepted'] is False and outer['source_stop_verified'] is False
      and outer['execution_admitted'] is False and set(outer['case_domain_sha256'])==set(IDS))
    raw=read(OUTPUT/'expense-check/result.json');report=parsed(raw)
    require(outer['checker_result_sha256']==sha(raw) and report['manifest_sha256']==launch['input_manifest_sha256']
      and report['format']=='expense-check-result/2' and report['registration_sha256']==pin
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
          pin=pin,operation_id=launch['operation_id']+':'+row['case_id'],case_id=row['case_id'],release_frame=RELEASE,parse=parsed)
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
        require(intent==dict(format='expense-case-intent/2',operation_id=launch['operation_id']+':'+row['case_id'],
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


def bwrap_child(parent_pid,parent_start):
    """Only the unique direct child of our still-original fixed checker.

    This is not a host PID scan or arbitrary-process cleanup permission. The
    pidfd survives PID reuse; executable/ppid/start time and parent's start time
    are independently rechecked before the first signal can be permitted.
    """
    require(proc_start(parent_pid)==parent_start)
    path=Path('/proc')/str(parent_pid)/'task'/str(parent_pid)/'children'
    raw=proc_bytes(path,4096);ids=raw.decode('ascii').split()
    require(len(ids)==1 and ids[0].isdigit());pid=int(ids[0]);start=proc_start(pid)
    owned=os.pidfd_open(pid,0)
    try:
        stat_raw=proc_bytes(Path('/proc')/str(pid)/'stat',4096)
        fields=stat_raw.rsplit(b')',1)[1].split()
        require(int(fields[1])==parent_pid and int(fields[19])==start
          and os.readlink(Path('/proc')/str(pid)/'exe')==str(BWRAP)
          and proc_start(pid)==start and proc_start(parent_pid)==parent_start
          and proc_bytes(path,4096).decode('ascii').split()==[str(pid)])
        return dict(pid=pid,start_ticks=start,parent_pid=parent_pid,parent_start_ticks=parent_start,
          executable=str(BWRAP),children_raw_base64=base64.b64encode(raw).decode(),
          stat_raw_base64=base64.b64encode(stat_raw).decode()),owned
    except BaseException:
        os.close(owned);raise


def gate_case(folder,inputs,launch,deadline,expiry):
    """Only the first fixed public input; no checker or subject is executed."""
    cases=parsed(read(inputs/'acceptance-cases.json'))['cases'];require(tuple(c['id'] for c in cases)==IDS)
    path=OUTPUT/'gate-eof-case'
    save(folder/'gate-view-intent.json',canonical(dict(path=str(path),input_sha256=sha(cases[0]['csv'].encode()),state='attempted')))
    guard(deadline,expiry);path.mkdir(mode=0o700)
    guard(deadline,expiry);(path/'work').mkdir(mode=0o700)
    guard(deadline,expiry);save(path/'input.csv',cases[0]['csv'].encode())
    return path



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


def diagnostic_sample(phase,owned,marker_path):
    require(phase in ('before-kill','after-kill','automatic-window','before-cleanup','after-cleanup-signals'))
    value=dict(phase=phase,monotonic_ns=time.monotonic_ns(),processes={})
    for label,(child,fd) in owned.items():
        require(label in ('launcher','bwrap','init'))
        row=dict(original=child)
        for key,observe in (('pidfd',lambda:pidfd_events(fd)),('stat',lambda:owned_stat(child))):
            try:row[key]=observe()
            except Exception as error:row[key]=dict(error_type=type(error).__name__,errno=getattr(error,'errno',None))
        value['processes'][label]=row
    try:value['marker']=marker(marker_path)
    except Exception as error:value['marker']=dict(error_type=type(error).__name__,errno=getattr(error,'errno',None))
    value['finished_monotonic_ns']=time.monotonic_ns()
    return value


def append_diagnostic(rows,row):
    # Bounded raw observation; a cap is an unknown, never a successful truncation.
    require(len(rows)<64 and len(canonical(rows+[row]))<=512*1024)
    rows.append(row)


def run(slot,pin):
    cfg,launch,inputs,frozen=manager_inputs(slot,pin)
    expiry=timestamp(cfg['expires_at']);deadline=time.monotonic()+min(90,expiry-time.time())
    guard(deadline,expiry)
    folder=BASE/'runs'/slot;folder.mkdir(mode=0o700)  # Existing/unknown slot is never adopted or rerun.
    save(folder/'intent.json',canonical({'format':'protected-checker-single-canary-intent/2','slot':slot,
      'registration_sha256':pin,'registration':cfg,'state':'attempted'}))
    result={'format':'protected-checker-single-canary-result/2','slot':slot,'registration_sha256':pin,
      'state':'unknown','passed':False,'process_exit_code':None,'reaped':False,'eof':False,
      'child':None,'automatic_namespace_absent':False,'cleanup_intervention':False,'cleanup_errors':[],
      'failure':None,'streams':{},'input_hashes_unchanged':False,'production_root_activated':False,
      'engineering_accepted':False,'source_writer_stop_verified':False,'execution_admitted':False}
    streams={n:bytearray() for n in ('stdout','stderr','status')};seen={n:0 for n in streams};truncated=[]
    process=selector=child_fd=launcher_fd=bwrap_fd=None;kill_ns=None;pair=None;original_bwrap=None;gate_root=None
    diagnostics=[];owned={};kill_completed_ns=None;automatic_gate='before-parent-signal'
    gate_read=gate_write=status_read=status_write=None;killed=False;first_marker=OUTPUT/'expense-check'/IDS[0]/'work/output.json'
    try:
        guard(deadline,expiry)
        if slot=='gate-eof':
            gate_read,gate_write=os.pipe2(os.O_CLOEXEC);status_read,status_write=os.pipe2(os.O_CLOEXEC)
            gate_root=gate_case(folder,inputs,launch,deadline,expiry)
            guard(deadline,expiry)
            argv=command(inputs,gate_root,gate_read,status_write,PROBE_SHA,sha(read(gate_root/'input.csv')),LAUNCHER,launch['expires_at']);fds=(gate_read,status_write)
        else:argv=[str(PYTHON),'-I','-B','-S',str(LAUNCHER),cfg['launch_config_sha256']];fds=()
        save(folder/'process-intent.json',canonical({'argv':argv,'state':'attempted'}))
        guard(deadline,expiry)
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
          cwd='/',env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},pass_fds=fds,close_fds=True,start_new_session=True)
        start=proc_start(process.pid);launcher_fd=os.pidfd_open(process.pid,0);require(proc_start(process.pid)==start)
        save(folder/'process-observed.json',canonical({'pid':process.pid,'start_ticks':start}))
        if gate_read is not None:os.close(gate_read);gate_read=None
        if status_write is not None:os.close(status_write);status_write=None
        selector=selectors.DefaultSelector()
        handles=[('stdout',process.stdout),('stderr',process.stderr)]
        if status_read is not None:handles.append(('status',status_read))
        for name,handle in handles:
            os.set_blocking(handle if type(handle) is int else handle.fileno(),False)
            selector.register(handle,selectors.EVENT_READ,name)
        while selector.get_map():
            guard(deadline,expiry)
            if kill_ns is not None:
                append_diagnostic(diagnostics,diagnostic_sample('automatic-window',owned,first_marker))
                death_window(pair,kill_ns,time.monotonic_ns())
            for key,_ in selector.select(.02):
                data=os.read(key.fd,65536)
                if not data:selector.unregister(key.fileobj);continue
                maximum=16384 if key.data=='status' else 262144;seen[key.data]+=len(data)
                remaining=maximum-len(streams[key.data]);streams[key.data].extend(data[:remaining])
                if len(data)>remaining:truncated.append(key.data);raise ValueError('raw stream limit')
            if slot=='gate-eof' and result['child'] is None and b'\n' in streams['status']:
                first=parsed(bytes(streams['status']).split(b'\n',1)[0]);result['child'],child_fd=namespace_child(first['child-pid'])
                save(folder/'namespace-observed.json',canonical(result['child']))
                save(folder/'gate-eof-intent.json',canonical({'frame_sent':False,'child':result['child']}))
                guard(deadline,expiry);os.close(gate_write);gate_write=None
            if slot=='parent-death' and not killed:
                observed=OUTPUT/'expense-check'/IDS[0]/'namespace-observed.json'
                release=OUTPUT/'expense-check'/IDS[0]/'release-intent.json'
                if observed.exists() and release.exists() and first_marker.exists():
                    original_raw=read(observed);original=parsed(original_raw);release_raw=read(release)
                    require(parsed(release_raw)==dict(child=original,frame_sha256=sha(RELEASE),operation_id=launch['operation_id']+':'+IDS[0],registration_sha256=cfg['launch_config_sha256']))
                    original_bwrap,bwrap_fd=bwrap_child(process.pid,start)
                    save(folder/'bwrap-observed.json',canonical(original_bwrap))
                    save(folder/'original-release-intent.json',release_raw)
                    pair=live_marker_pair(first_marker,deadline,expiry)
                    result['child'],child_fd=namespace_child(original['pid']);same_original_child(original,result['child'])
                    save(folder/'namespace-original.json',original_raw)
                    save(folder/'namespace-observed.json',canonical(result['child']))
                    save(folder/'live-writer-before-kill.json',canonical(pair))
                    save(folder/'kill-parent-intent.json',canonical({'pid':process.pid,'start_ticks':start,'signal':9,
                      'original_marker_pair_sha256':sha(canonical(pair))}))
                    owned={'launcher':({'pid':process.pid,'start_ticks':start},launcher_fd),
                        'bwrap':(original_bwrap,bwrap_fd),'init':(result['child'],child_fd)}
                    append_diagnostic(diagnostics,diagnostic_sample('before-kill',owned,first_marker))
                    guard(deadline,expiry);kill_window(pair)
                    kill_ns=time.monotonic_ns();signal.pidfd_send_signal(launcher_fd,signal.SIGKILL);killed=True
                    kill_completed_ns=time.monotonic_ns();automatic_gate='waiting-for-stream-eof'
                    save(folder/'kill-parent-completed.json',canonical(dict(pid=process.pid,start_ticks=start,
                        signal=9,syscall_returned=True,call_started_monotonic_ns=kill_ns,
                        call_completed_monotonic_ns=kill_completed_ns)))
                    append_diagnostic(diagnostics,diagnostic_sample('after-kill',owned,first_marker))
                    death_window(pair,kill_ns,time.monotonic_ns())
        result['eof']=True
        if kill_ns is not None:automatic_gate='waiting-for-original-process-reap'
        result['process_exit_code']=process.wait(timeout=max(.01,deadline-time.monotonic()));result['reaped']=True
        guard(deadline,expiry)
        if slot=='positive':
            require(result['process_exit_code']==0);result['probes']=positive_records(launch)
            result['marker_observations']=stopped_markers([OUTPUT/'expense-check'/case/'work/output.json' for case in IDS],deadline,expiry)
        else:
            require(result['child'] is not None)
            if kill_ns is not None:automatic_gate='waiting-for-init-and-bwrap-path-absence'
            while not original_absent(result['child']) or (original_bwrap is not None and not original_absent(original_bwrap)):
                guard(deadline,expiry)
                if kill_ns is not None:
                    append_diagnostic(diagnostics,diagnostic_sample('automatic-window',owned,first_marker))
                    death_window(pair,kill_ns,time.monotonic_ns())
                time.sleep(.01)
            if kill_ns is not None:
                observed_ns=time.monotonic_ns();death_window(pair,kill_ns,observed_ns)
                result['automatic_stop_timing']={'kill_ns':kill_ns,'absence_and_eof_observed_ns':observed_ns,
                  'parent_return_not_before_ns':pair['second']['parent_return_not_before_ns']}
            result['automatic_namespace_absent']=True
            result['original_bwrap_absent']=original_bwrap is not None and original_absent(original_bwrap)
            if slot=='gate-eof':
                status=[parsed(line) for line in bytes(streams['status']).splitlines()]
                require(result['process_exit_code']==2 and len(status)==2 and status[0]['child-pid']==result['child']['pid']
                  and status[1]=={'exit-code':2} and set(p.name for p in OUTPUT.iterdir())=={'gate-eof-case'}
                  and set(p.name for p in gate_root.iterdir())=={'input.csv','work'} and not list((gate_root/'work').iterdir())
                  and streams['stdout']==b'' and not (ROOT/'launch-intent.json').exists() and not RECORDS.exists())
            else:
                require(killed and result['process_exit_code']==-signal.SIGKILL and not (ROOT/'launch-result.json').exists())
                result['marker_observations']=stopped_markers([first_marker],deadline,expiry)
        require(all(read(p,32*LIMIT)==raw for p,raw in frozen.items()))
        require(parsed(frozen[BASE/'control/runtime-inventory.json'])==runtime_inventory())
        guard(deadline,expiry);result['input_hashes_unchanged']=True;result['passed']=True;result['state']='observed'
    except BaseException as exc:
        result['failure']=type(exc).__name__
        if kill_ns is not None:result['automatic_failure_gate']=automatic_gate
    finally:
        end=time.monotonic()+10
        def error(step,exc):result['cleanup_errors'].append({'step':step,'type':type(exc).__name__,'errno':getattr(exc,'errno',None)})
        if owned:
            try:append_diagnostic(diagnostics,diagnostic_sample('before-cleanup',owned,first_marker))
            except Exception as exc:error('append-final-diagnostic',exc)
            try:
                save(folder/'automatic-window-observations.json',canonical(dict(format='owned-parent-death-diagnostics/1',
                    kill_call_started_ns=kill_ns,kill_call_completed_ns=kill_completed_ns,samples=diagnostics,
                    automatic_gate=automatic_gate,automatic_pass=bool(result['passed']),pidfd_exit_is_path_absence=False)))
            except Exception as exc:error('preserve-automatic-diagnostics',exc)
        if result['child'] is not None:
            try:
                if not original_absent(result['child']):
                    result['cleanup_intervention']=True;signal.pidfd_send_signal(child_fd,signal.SIGKILL)
            except Exception as exc:error('kill-original-init',exc)
        if original_bwrap is not None:
            try:
                if not original_absent(original_bwrap):
                    result['cleanup_intervention']=True;signal.pidfd_send_signal(bwrap_fd,signal.SIGKILL)
            except Exception as exc:error('kill-original-bwrap-child',exc)
        if process is not None and not result['reaped']:
            try:
                if process.poll() is None:
                    result['cleanup_intervention']=True
                    if launcher_fd is not None:signal.pidfd_send_signal(launcher_fd,signal.SIGKILL)
                    else:process.kill()
            except Exception as exc:error('kill-original-process',exc)
            try:process.wait(timeout=max(.01,end-time.monotonic()));result['reaped']=True
            except Exception as exc:error('wait-original-process',exc)
        if owned:
            try:save(folder/'after-cleanup-signals.json',canonical(diagnostic_sample('after-cleanup-signals',owned,first_marker)))
            except Exception as exc:error('preserve-cleanup-diagnostics',exc)
        for label,fd in [('gate-read',gate_read),('gate-write',gate_write),('status-read',status_read),
          ('status-write',status_write),('child-pidfd',child_fd),('launcher-pidfd',launcher_fd),('bwrap-pidfd',bwrap_fd)]:
            if fd is not None:
                try:os.close(fd)
                except Exception as exc:error('close-'+label,exc)
        if selector is not None:
            try:selector.close()
            except Exception as exc:error('close-selector',exc)
        if process is not None:
            for label in ('stdout','stderr'):
                try:getattr(process,label).close()
                except Exception as exc:error('close-'+label,exc)
        if result['child'] is not None:
            try:
                while not original_absent(result['child']) and time.monotonic()<end:time.sleep(.01)
                result['namespace_absent_after_cleanup']=original_absent(result['child'])
                if not result['namespace_absent_after_cleanup']:raise ValueError('namespace absence unknown')
            except Exception as exc:error('observe-owned-init',exc)
        if original_bwrap is not None:
            try:
                while not original_absent(original_bwrap) and time.monotonic()<end:time.sleep(.01)
                result['bwrap_absent_after_cleanup']=original_absent(original_bwrap)
                if not result['bwrap_absent_after_cleanup']:raise ValueError('original bwrap absence unknown')
            except Exception as exc:error('observe-original-bwrap-absence',exc)
        for name,data in streams.items():
            result['streams'][name]={'sha256':sha(data),'size':len(data),'observed_size':seen[name],'truncated':name in truncated}
            try:save(folder/name,bytes(data))
            except Exception as exc:error('preserve-'+name,exc)
        if result['cleanup_errors'] or result['cleanup_intervention'] or not result['reaped'] or not result['eof']:
            result['passed']=False;result['state']='unknown'
        save(folder/'result.json',canonical(result))
    return result


def stop(signum,frame):
    global STOP
    STOP=True


def main():
    require(len(sys.argv)==3 and sys.argv[0]==str(MANAGER))
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,stop)
    value=run(sys.argv[1],sys.argv[2])
    print(json.dumps({k:value[k] for k in ('format','slot','state','passed','engineering_accepted','execution_admitted')}))
    return 0 if value['passed'] else 2


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:raise SystemExit(2)
