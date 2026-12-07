"""SOURCE ONLY: four original product-installation phases after observed ABI pass.

This is a proposed new runtime boundary, not inherited checker admission. Only
original installation APIs and exact cached dependencies execute; no application
listener, provider, model, task grant or arbitrary command. Originals/unknown
are preserved. Per-phase exclusive provenance is not another product Store.
"""
import base64
import hashlib
import importlib.util
import json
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
from datetime import datetime,timezone
BASE=Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-20261207')
CONTROL=BASE/'control'
ORIGINAL_ROOT=BASE.parent/'native-first-delivery-20261207-install-runtime'
ROOT=BASE.parent/'native-first-delivery-20261207-install-runtime-abi-r2'
ORIGINAL_ABI_FILES={'source-deployment-result.json': '03f2e3bb96b1dfaccc8820fd6e4e2179d0e5104255776f03a6a850db88cdb56a', 'install-domain.py': '260f35422772c6ff1b695abc03c16e31dd6a1215a57218bf5cfe8d47fab6a755', 'runtime-inventory.json': 'aca05f10c8b18bd3d3c903ea04f49cf68f69aa95309069d39762772af204cede', 'abi.json': 'e76402a18aaf275bc2e353afb8ab66f0bfa7ea1d3cbfd2947db19183ff95bd88', 'abi-review.json': 'd0462f4269d124fed37b26ace82388aa5e7099240897ebb22faffd33786c3401', 'abi-result.json': '3e38b8f982f45ae937f963d29defcc44c0786b1c4d1503d7504831ea2b55d019', 'abi/status': '2a2d4e5913c9a2d9042a698c060a5e461e04eaf71166198219eebfb0305bdacb', 'abi/stderr': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'abi/stdout': '055d6c46b3def18eed53f4982aa67b8cf789c90a1e2dee3f2aa6e5fedf636b5d'}
LAUNCHER=ROOT/'install-product-domain-r2.py'
SUCCESSFUL_ABI_FILES={'source-deployment-result.json': '4a50dcc6d726d6375cc55d4c0952f390af11248eabd6dddf72c05e53202f696a', 'install-domain.py': '3e72d2baf74552fc74810619ffc977be104a3b5ace0a5cbb29fb31848dc1a261', 'runtime-inventory.json': 'aca05f10c8b18bd3d3c903ea04f49cf68f69aa95309069d39762772af204cede', 'abi.json': '6d14f2c849e534bde38b824b6ddabf349976d211f16c386a7bc0ab961ddf196b', 'abi-review.json': 'a592e8998168f3b0761db1f7498da31cb810ad956841be0519aa0e6238e7acf0', 'abi-result.json': '68cfa080ea3408902e86ede6c6a82068270cb5f32b8d986dceb11be5da74a828', 'abi/status': 'b432eff579e343faef33d1d2261a865d6de63e3b211c8e1110262102c19255fd', 'abi/stderr': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'abi/stdout': '592bd44d6c0456458b6faed46a143bbc7c2b89a52cde369d1963acdd6460af07'}
PYTHON=Path('/usr/bin/python3.14')
BWRAP=Path('/usr/bin/bwrap')
GIT=Path('/usr/bin/git')
PYTHON_SHA='b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700'
BWRAP_SHA='523da3e7399044be5163aee6f57a77a6bef7454376e28f0a0627920bae1b76b6'
ENTRY_SHA='daa730171e63fa3a5851ae04a9aa339f04d146549b4168d6c158fce823405d02'
CALLER_SHA='36f902eeab4369f0106ea7baa72fd5893d486b1b36c785c77b69f4d7df5dcd02'
MATERIALIZER_SHA='4daf2a87ba0425fd1e6588d26b9a46465ba29b874d0101c348e7e2c4f1ac180e'
RUNTIME_SHA='aca05f10c8b18bd3d3c903ea04f49cf68f69aa95309069d39762772af204cede'
SOURCE_SHA='f33da874aee5a76e7f6dd67e6c8cc711d589b70e26e5ffc276adb93cadbf694f'
DEPS_SHA='c118a8ae6688c1da96a368ee839d9ef2c6dd29f0dbc22591f2f2abeee4d826ad'
PHASES=('abi','prepare','apply','materialize','resources')
LIBRARIES=(Path('/usr/lib/python3.14'),Path('/usr/lib/x86_64-linux-gnu'))
HASH=re.compile(r'[0-9a-f]{64}\Z')
LIMIT=1048576
RELEASE=b'V4-FIXED-INSTALL-PHASE\n'
STOP=False
DIAGNOSTIC_STAGE='entry'
DIAGNOSTIC_STAGES=frozenset(('entry','gate','packet','gate_deadline','identity','environment','capabilities','pid_set','exclusions','routes','fixed_inputs','abi_imports','abi_origins','abi_schema','abi_extension','abi_post_inputs','product_exec'))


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

def stop_requested(signum,frame):
    global STOP
    STOP=True

def _platform():
    require(sys.platform=='linux' and os.getuid()==os.geteuid()==1000 and not STOP)


def guard(end,expiry):
    require(not STOP and time.monotonic()<end and time.time()<expiry)


def runtime_check():
    raw=read(ROOT/'runtime-inventory.json',8*LIMIT);require(sha(raw)==RUNTIME_SHA)
    expected=parsed(raw);observed={};total=0
    for root in LIBRARIES:
        directory(root)
        for current,dirs,files in os.walk(root,followlinks=False):
            for path in [Path(current),*(Path(current)/n for n in sorted(dirs+files))]:
                name=str(path)
                if name in observed:continue
                info=path.lstat();require(info.st_uid==0 and (stat.S_ISLNK(info.st_mode) or not info.st_mode&0o022))
                require(name in expected)
                if stat.S_ISLNK(info.st_mode):value=dict(kind='symlink',target=os.readlink(path))
                elif stat.S_ISDIR(info.st_mode):value=dict(kind='directory')
                else:
                    # The original inventory admits only these exact bytes; no
                    # generic enlargement or unobserved runtime tree additions.
                    require(expected[name].get('kind')=='file' and info.st_size==expected[name]['size'] and info.st_size<=140*LIMIT)
                    data=read(path,expected[name]['size']);total+=len(data);require(total<=1024*LIMIT)
                    value=dict(kind='file',size=len(data),sha256=sha(data))
                require(value==expected[name]);observed[name]=value;require(len(observed)<=5000)
    require(observed==expected);return dict(sha256=sha(raw),entries=len(observed),bytes=total)


def fixed_inputs():
    """No product or third-party imports on the credentialed outside process."""
    frozen={}
    for name,pin in [('website-entry-r2.py',ENTRY_SHA),('initialize-product-r2.py',CALLER_SHA),
                     ('materialize-startup-r2.py',MATERIALIZER_SHA),('website-source-pins-r2.json',SOURCE_SHA),
                     ('website-dependency-pins.json',DEPS_SHA)]:
        path=CONTROL/name;raw=read(path,4*LIMIT);require(sha(raw)==pin);frozen[path]=raw
    for root,name in [(CONTROL/'product-r2','website-source-pins-r2.json'),(CONTROL/'python14','website-dependency-pins.json')]:
        mapping=parsed(frozen[CONTROL/name])['sha256'];require(type(mapping) is dict and len(mapping)==(82 if root==CONTROL/'product-r2' else 125))
        found=set()
        for current,dirs,files in os.walk(root,followlinks=False):
            for d in dirs:require(not (Path(current)/d).is_symlink())
            for f in files:
                p=Path(current)/f;rel=str(p.relative_to(root));require(rel in mapping)
                raw=read(p,4*LIMIT);require(sha(raw)==mapping[rel]);frozen[p]=raw;found.add(rel)
        require(found==set(mapping))
    return frozen


def phase_slot(phase):
    require(phase in ('prepare','apply','materialize','resources'))
    return 'prepare-r2' if phase=='prepare' else phase

def packet(phase,pin):
    require(phase in PHASES and type(pin) is str and HASH.fullmatch(pin))
    raw=read(ROOT/(phase_slot(phase)+'.json'),65536);v=parsed(raw)
    fields={'format','phase','operation_id','launcher_sha256','input_sha256','git_sha256','review_sha256','created_at','expires_at'}
    require(sha(raw)==pin and canonical(v)==raw and type(v) is dict and set(v)==fields
        and v['format']=='native-install-runtime-phase/1' and v['phase']==phase
        and phase in ('prepare','apply','materialize','resources') and v['operation_id']=='native-first-delivery-20261207:install-runtime:'+phase_slot(phase)
        and type(v['launcher_sha256']) is str and HASH.fullmatch(v['launcher_sha256'])
        and type(v['review_sha256']) is str and HASH.fullmatch(v['review_sha256'])
        and (v['input_sha256'] is None if phase=='abi' else type(v['input_sha256']) is str and HASH.fullmatch(v['input_sha256']))
        and (type(v['git_sha256']) is str and HASH.fullmatch(v['git_sha256']) if phase=='prepare' else v['git_sha256'] is None)
        and 0<timestamp(v['expires_at'])-timestamp(v['created_at'])<=300)
    require(sha(read(LAUNCHER))==v['launcher_sha256'])
    review=read(ROOT/(phase_slot(phase)+'-review.json'),65536);require(sha(review)==v['review_sha256'])
    # Independent review bytes are externally authenticated, not generated here.
    r=parsed(review);require(type(r) is dict and set(r)=={'format','decision','phase','launcher_sha256','runtime_sha256','source_sha256','dependencies_sha256','input_sha256','git_sha256','created_at','expires_at'}
        and r==dict(format='native-install-runtime-review/1',decision='GO_FIXED_INSTALL_PHASE_ONCE',phase=phase,
            launcher_sha256=v['launcher_sha256'],runtime_sha256=RUNTIME_SHA,source_sha256=SOURCE_SHA,
            dependencies_sha256=DEPS_SHA,input_sha256=v['input_sha256'],git_sha256=v['git_sha256'],
            created_at=v['created_at'],expires_at=v['expires_at']))
    require(timestamp(v['created_at'])<=time.time()<timestamp(v['expires_at']))
    if phase!='abi':
        p=CONTROL/('resource-source-observation.json' if phase=='materialize' else ('installation-prepare-r2.json' if phase=='prepare' else 'installation-'+phase+'.json'))
        original=read(p,65536);require(sha(original)==v['input_sha256'])
        x=parsed(original);expiry=x['expires_at']
        require(timestamp(v['expires_at'])<=timestamp(expiry))
    return v,raw


def command(phase,pin,gate_fd,status_fd):
    require(phase in PHASES and HASH.fullmatch(pin) and type(gate_fd) is int and type(status_fd) is int
        and min(gate_fd,status_fd)>=3 and gate_fd!=status_fd)
    a=[str(BWRAP),'--json-status-fd',str(status_fd),'--sync-fd',str(gate_fd),
       '--unshare-user','--unshare-pid','--unshare-net','--unshare-ipc','--unshare-uts','--unshare-cgroup',
       '--as-pid-1','--die-with-parent','--new-session','--cap-drop','ALL','--clearenv',
       '--setenv','PATH','/usr/bin','--setenv','HOME','/tmp','--setenv','LANG','C.UTF-8',
       '--dir','/usr','--dir','/usr/bin','--dir','/usr/lib',
       '--ro-bind',str(PYTHON),str(PYTHON),
       '--ro-bind','/usr/lib/python3.14','/usr/lib/python3.14',
       '--ro-bind','/usr/lib/x86_64-linux-gnu','/usr/lib/x86_64-linux-gnu',
       '--symlink','usr/lib','/lib','--symlink','usr/lib/x86_64-linux-gnu','/lib64',
       '--proc','/proc','--dev','/dev','--tmpfs','/tmp']
    # Same logical absolute paths; no rewritten plan/Store references. The
    # runtime provenance root is RO in the child and is outside writable BASE.
    a+=['--ro-bind',str(ROOT),str(ROOT),'--ro-bind' if phase=='abi' else '--bind',str(BASE),str(BASE)]
    for p in sorted(BASE.iterdir()):
        require(not p.is_symlink())
        if p.name in ('control','project','installation','console-inputs','resource-startup'):continue
        require(re.fullmatch(r'source-deployment-(?:intent|result|[0-9]{3}-(?:intent|result))\.json',p.name) is not None
            and stat.S_ISREG(p.lstat().st_mode))
        a+=['--ro-bind',str(p),str(p)]
    if phase=='materialize':
        # This trusted API creates only four original provenance/output files
        # in CONTROL. Existing control files and both code trees stay RO.
        for p in sorted(CONTROL.iterdir()):
            require(not p.is_symlink());a+=['--ro-bind',str(p),str(p)]
    else:a+=['--ro-bind',str(CONTROL),str(CONTROL)]
    if phase=='prepare':a+=['--ro-bind',str(GIT),str(GIT)]
    return a+['--chdir','/','--',str(PYTHON),'-I','-B','-S',str(LAUNCHER),'inside',phase,str(gate_fd),pin]


def stage(name):
    global DIAGNOSTIC_STAGE
    require(name in DIAGNOSTIC_STAGES)
    DIAGNOSTIC_STAGE=name


def check_environment(value):
    # bubblewrap v0.11.1 sets PWD after --chdir, even after --clearenv.
    # Only the fixed literal '/' is accepted; no ambient value is logged.
    require(value=={'PATH':'/usr/bin','HOME':'/tmp','LANG':'C.UTF-8','PWD':'/'})


def child_preflight():
    stage('identity')
    require(sys.platform=='linux' and sys.version_info[:2]==(3,14) and os.getpid()==1
        and os.getuid()==os.geteuid()==1000 and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode)
    stage('environment');check_environment(dict(os.environ))
    stage('capabilities');status=Path('/proc/self/status').read_text()
    require(re.search(r'^CapEff:\s+0+$',status,re.M) is not None)
    stage('pid_set');require({p.name for p in Path('/proc').iterdir() if p.name.isdecimal()}=={'1'})
    stage('exclusions')
    for p in ('/home/ubuntu/.codex','/home/ubuntu/.ssh','/run/user/1000/bus','/sys/fs/cgroup','/var/run/docker.sock'):
        require(not os.path.lexists(p))
    # No connect/DNS: private network namespace plus bounded route evidence.
    stage('routes')
    for p in ('/proc/net/route','/proc/net/ipv6_route'):
        raw=Path(p).read_bytes();require(len(raw)<=65536)
        rows=raw.decode('ascii').splitlines()
        if p.endswith('/route'):rows=rows[1:]
        for row in rows:
            if row.strip():require((row.split()[0] if p.endswith('/route') else row.split()[-1])=='lo')
    stage('fixed_inputs');fixed_inputs()
    return dict(pid=1,uid=1000,python=sys.version,dependency_sha256=DEPS_SHA,source_sha256=SOURCE_SHA)


def abi():
    stage('abi_imports')
    deps=CONTROL/'python14';sys.path.insert(0,str(deps))
    import attr,attrs,jsonschema,jsonschema_specifications,referencing,rpds,typing_extensions
    import rpds.rpds
    modules=(attr,attrs,jsonschema,jsonschema_specifications,referencing,rpds,rpds.rpds,typing_extensions)
    stage('abi_origins')
    origins={m.__name__:str(Path(m.__file__).relative_to(deps)) for m in modules}
    require(origins['rpds.rpds']=='rpds/rpds.cpython-314-x86_64-linux-gnu.so')
    stage('abi_schema')
    validator=jsonschema.Draft202012Validator({'type':'object','properties':{'n':{'type':'integer'}},'required':['n'],'additionalProperties':False})
    require(not list(validator.iter_errors({'n':3})) and len(list(validator.iter_errors({'n':'wrong'})))==1)
    stage('abi_extension')
    require(rpds.HashTrieMap({'fixed':7})['fixed']==7)
    # The real C-extension and the projected schema dependencies loaded. This
    # proves this small ABI path only, not the website/server/provider path.
    stage('abi_post_inputs');fixed_inputs()
    print(canonical(dict(format='native-python314-abi/1',state='observed',origins=origins,
        extension_loaded=True,positive_schema=True,negative_schema=True,website_started=False)).decode())


def inside(phase,gate_fd,pin):
    stage('gate')
    end=time.monotonic()+5;raw=b''
    try:
        while time.monotonic()<end:
            ready,_,_=select.select([gate_fd],[],[],max(0,end-time.monotonic()))
            require(ready);part=os.read(gate_fd,len(RELEASE)+1-len(raw))
            if not part:require(raw==RELEASE);break
            raw+=part;require(len(raw)<=len(RELEASE) and RELEASE.startswith(raw))
        else:raise TimeoutError('original install release absent')
    finally:os.close(gate_fd)
    stage('packet');v,_=packet(phase,pin)
    stage('gate_deadline');guard(end,timestamp(v['expires_at']))
    facts=child_preflight();print(canonical(dict(format='native-install-domain-preflight/1',facts=facts)).decode(),flush=True)
    require(time.time()<timestamp(v['expires_at']))
    if phase=='abi':abi();return
    stage('product_exec')
    target=CONTROL/('materialize-startup-r2.py' if phase=='materialize' else 'initialize-product-r2.py')
    expected=MATERIALIZER_SHA if phase=='materialize' else CALLER_SHA
    require(sha(read(target))==expected and time.time()<timestamp(v['expires_at']))
    args=[str(PYTHON),'-I','-B','-S',str(target)]+([] if phase=='materialize' else [phase])+[v['input_sha256']]
    os.execve(str(PYTHON),args,{'PATH':'/usr/bin','HOME':'/tmp','LANG':'C.UTF-8'})


def limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(8*LIMIT,8*LIMIT))
    resource.setrlimit(resource.RLIMIT_CPU,(90,90))
    resource.setrlimit(resource.RLIMIT_AS,(512*LIMIT,512*LIMIT))
    resource.setrlimit(resource.RLIMIT_NOFILE,(128,128))


def prior_abi():
    # Exact failed original, not absence-as-permission or a fresh unknown retry.
    # Old result/config/raw bytes are never rewritten, and no old window reused.
    observed={name:read(ORIGINAL_ROOT/name,8*LIMIT) for name in ORIGINAL_ABI_FILES}
    require(all(sha(raw)==ORIGINAL_ABI_FILES[name] for name,raw in observed.items()))
    original=parsed(observed['abi-result.json'])
    child=original['child']
    require(original['state']=='unknown' and original['process_exit_code']==2 and original['eof'] is True
        and original['reaped'] is True and original['namespace_init_absent'] is True
        and original['release_attempted'] is True and original['input_hashes_unchanged'] is True
        and original['cleanup_errors']==[] and original['output_limit_exceeded'] is False
        and child['pid']==16732 and child['start_ticks']==9409033 and original_absent(child))
    return dict(original_result_sha256=ORIGINAL_ABI_FILES['abi-result.json'],
        original_copy_result_sha256=ORIGINAL_ABI_FILES['source-deployment-result.json'],
        original_namespace_init_absent=True,original_files_sha256=dict(ORIGINAL_ABI_FILES))


def prior_successful_abi():
    observed={name:read(ROOT/name,8*LIMIT) for name in SUCCESSFUL_ABI_FILES}
    require(all(sha(raw)==SUCCESSFUL_ABI_FILES[name] for name,raw in observed.items()))
    original=parsed(observed['abi-result.json']);child=original['child']
    require(original['state']=='process_observed' and original['process_exit_code']==0
        and original['eof'] is True and original['reaped'] is True and original['namespace_init_absent'] is True
        and original['input_hashes_unchanged'] is True and original['cleanup_errors']==[] and original['failure'] is None
        and child['pid']==17145 and child['start_ticks']==9479226 and original_absent(child))
    lines=[parsed(line) for line in observed['abi/stdout'].splitlines()]
    require(len(lines)==2 and lines[1]['extension_loaded'] is True and lines[1]['positive_schema'] is True
        and lines[1]['negative_schema'] is True and lines[1]['origins']['rpds.rpds']=='rpds/rpds.cpython-314-x86_64-linux-gnu.so')
    return dict(original_files_sha256=dict(SUCCESSFUL_ABI_FILES),original_namespace_init_absent=True)


def original_prepare_diagnosis(phase):
    # These exact original effects are historical evidence, never reset/adopted as a new attempt.
    pins = {'prepare-diagnostic-result.json': 'a10c374d043db7114783e4a7e2da949b58084ac5dfbc94974d3fbcd0a209bf0a', 'prepare-diagnostic/status': '7943d03ae5e7145a3d354f5506530c10ae873a9c211053d2a2d6189523f684b8', 'prepare-diagnostic/stderr': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'prepare-diagnostic/stdout': '5b8aa3f1ef23d9595c8a3cf70c4ebde9d73e6f65ab52604627817fff4757f59e', 'install-product-domain.py': 'c48afdabc41f2f9836176d8f13c3248eeede2031595524ab8f04d6b12a8e3940', 'prepare-result.json': 'b592188eecce1e31a74d135a21aac02695865c43c11ff81fb33e97ed1892cd4a', 'prepare-review.json': '429f0c63a4fd0b33cf6968d4e906c9a764a35b313f67d90de7ce6c07b5fff6f9', 'prepare.json': 'b75f739ead9aabbaebdcfa8740a6925decc7cff1514a224b17a911a5126653ac', 'prepare/status': 'ea8ff7e849033f73e11f1ac58d34b5ebc02de346ae71ad8351a22914e28d564d', 'prepare/stderr': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'prepare/stdout': '973f087340d2e8d14bcf70bd002781607c7a053a28f7ce2e4152dcaabac0b184'}
    values = {name: read(ROOT/name, 8*LIMIT) for name in pins}
    require(all(sha(raw)==pins[name] for name,raw in values.items()))
    failed=parsed(values['prepare-result.json']);diagnostic=parsed(values['prepare-diagnostic-result.json'])
    require(failed['state']=='unknown' and failed['process_exit_code']==2
        and failed['child']['pid']==17289 and failed['child']['start_ticks']==9568886)
    require(diagnostic['state']=='process_observed' and diagnostic['process_exit_code']==0
        and diagnostic['child']['pid']==17969 and diagnostic['child']['start_ticks']==9679461)
    for value in (failed,diagnostic):
        require(value['eof'] is True and value['reaped'] is True and value['namespace_init_absent'] is True
            and value['cleanup_errors']==[] and value['input_hashes_unchanged'] is True
            and original_absent(value['child']))
    if phase=='prepare':
        # The actual installation never created its intent/project. Any new/partial effect blocks this successor.
        for name in ('project','installation','console-inputs','resource-startup'):
            require(not os.path.lexists(BASE/name))
    return dict(original_files_sha256=pins,original_prepare_preserved=True,diagnosis_retained=True)


def run(phase,pin):
    _platform()
    require(phase in ('prepare','apply','materialize','resources'))
    original=prior_abi();successful_abi=prior_successful_abi();prepare_diagnosis=original_prepare_diagnosis(phase)
    require(sys.version_info[:2]==(3,14) and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode)
    directory(ROOT,True);directory(BASE,True);directory(CONTROL,True)
    config,config_raw=packet(phase,pin)
    start=time.monotonic();expiry=timestamp(config['expires_at'])
    deadline=start+min(180,expiry-time.time());guard(deadline,expiry)
    frozen=fixed_inputs()
    for path,pin2 in ((PYTHON,PYTHON_SHA),(BWRAP,BWRAP_SHA)):
        data=read(path,32*LIMIT);require(sha(data)==pin2);frozen[path]=data
    if phase=='prepare':
        # Git is a root-owned distro binary (possibly packaged hard links).
        info=GIT.lstat();require(stat.S_ISREG(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022)
        fd=os.open(GIT,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
        try:
            data=os.read(fd,32*LIMIT+1);require(len(data)==info.st_size and identity(info)==identity(os.fstat(fd))==identity(GIT.lstat()))
        finally:os.close(fd)
        require(sha(data)==config['git_sha256']=='5516c9f362c29376ab9a499a33082f9f611941d8c75930c880e30ad109e39c9a')
    runtime=runtime_check();guard(deadline,expiry)
    RECORDS=ROOT/phase_slot(phase)
    intent_path=ROOT/(phase_slot(phase)+'-intent.json')
    result_path=ROOT/(phase_slot(phase)+'-result.json')
    # These original exclusive files are not PMO state, nor a new attempt ID.
    require(not os.path.lexists(intent_path) and not os.path.lexists(result_path) and not os.path.lexists(RECORDS))
    require(deadline>time.monotonic())
    save(intent_path,canonical(dict(format='native-install-runtime-intent/1',
        registration_sha256=pin,registration=config,state='attempted')))
    RECORDS.mkdir(mode=0o700)
    fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:os.fsync(fd)
    finally:os.close(fd)
    streams={k:bytearray() for k in ('stdout','stderr','status')}
    result=dict(format='native-install-runtime-observation/1',phase=phase,runtime=runtime,original_prepare_diagnosis=prepare_diagnosis,original_failed_abi=original,original_successful_abi=successful_abi,registration_sha256=pin,
        operation_id=config['operation_id'],state='unknown',process_exit_code=None,eof=False,reaped=False,
        child=None,release_attempted=False,namespace_init_absent=False,input_hashes_unchanged=False,
        installation_result_sha256=None,cleanup_errors=[],failure=None,engineering_accepted=False,
        source_stop_verified=False,execution_admitted=False,website_started=False,provider_called=False,task_grant_created=False,output_limit_exceeded=False,
        truncated_streams=[],observed_stream_bytes={k:0 for k in streams})
    process=None;selector=None;gate_read=gate_write=status_read=status_write=child_fd=None
    try:
        gate_read,gate_write=os.pipe2(os.O_CLOEXEC)
        status_read,status_write=os.pipe2(os.O_CLOEXEC)
        argv=command(phase,pin,gate_read,status_write)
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
                raise TimeoutError('original install deadline')
            for key,_ in selector.select(min(.1,max(0,deadline-time.monotonic()))):
                raw=os.read(key.fd,65536)
                if not raw:selector.unregister(key.fileobj);continue
                limit=16384 if key.data=='status' else 4*LIMIT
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
        require(read(ROOT/(phase_slot(phase)+'.json'),65536)==config_raw)
        result['input_hashes_unchanged']=all(read(path,32*LIMIT if path in (PYTHON,BWRAP) else 4*LIMIT)==raw for path,raw in frozen.items())
        require(result['input_hashes_unchanged'])
        require(result['process_exit_code']==0)
        lines=bytes(streams['stdout']).splitlines()
        require(len(lines)==2)
        preflight,returned=map(parsed,lines)
        require(preflight.get('format')=='native-install-domain-preflight/1')
        expected='native-python314-abi/1' if phase=='abi' else 'native-startup-materialized/1' if phase=='materialize' else 'native-website-install-observation/1'
        require(returned.get('format')==expected)
        if phase=='abi':require(returned.get('state')=='observed' and returned.get('extension_loaded') is True)
        elif phase=='materialize':require(returned.get('store_written') is False and 'output_sha256' in returned)
        else:require(returned.get('phase')==phase and returned.get('manifest_sha256')==config['input_sha256'] and 'original_result' in returned)
        result['installation_result_sha256']=sha(lines[1])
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
                if process.poll() is None:process.kill()  # Original owned handle; namespace init pidfd is the independent cleanup target.
            except Exception as exc:error('kill-original-bwrap',exc)
            try:
                process.wait(timeout=max(.01,cleanup_end-time.monotonic()));result['reaped']=True
            except Exception as exc:error('wait-original-bwrap',exc)
        # Gate EOF without the exact frame never starts an installation API. Each close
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
        save(result_path,canonical(result))
    return result


def main():
    if len(sys.argv)==5 and sys.argv[0]==str(LAUNCHER) and sys.argv[1]=='inside':
        require(re.fullmatch(r'[0-9]+',sys.argv[3]) is not None)
        inside(sys.argv[2],int(sys.argv[3]),sys.argv[4]);return 0
    require(len(sys.argv)==3 and sys.argv[0]==str(LAUNCHER))
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,stop_requested)
    value=run(sys.argv[1],sys.argv[2])
    records={}
    for name in ('stdout','stderr','status'):
        raw=read(ROOT/phase_slot(sys.argv[1])/name,4*LIMIT)
        require(sha(raw)==value['streams'][name]['sha256'] and len(raw)==value['streams'][name]['size'])
        records[name]=dict(sha256=sha(raw),size=len(raw),base64=base64.b64encode(raw).decode('ascii'))
    print(canonical(dict(format='native-install-runtime-export/1',observation=value,raw_streams=records)).decode())
    return 0 if value['state']=='process_observed' else 2

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(canonical(dict(format='native-install-runtime-observation/1',state='unknown',error_type=type(error).__name__,diagnostic_stage=DIAGNOSTIC_STAGE,original_provenance_retained=True)).decode())
        raise SystemExit(2)
