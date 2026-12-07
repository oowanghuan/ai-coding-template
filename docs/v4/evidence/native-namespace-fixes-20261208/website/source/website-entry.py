"""Prospective fixed website entry INSIDE the original reviewed user service.

SOURCE ONLY. No systemd/SSH/install/provider wrapper is created here. Reuses the
existing installed Store, three original startup receipts, service/console,
capture, fixed checker and recovery factory. The outside manager owns admission,
original service creation/stop and this entry's pipes. Hashes are not admission.

After the original layout exists, a bounded one-shot manager gate supplies the
independently authenticated recovery review pin. No capability is delivered,
task authorization supplied, or browser execution enabled before this gate.
The review itself is never generated here. Existing unknown session intent is
not retried. This finite first-delivery entry is not a perpetual website daemon.
"""
from contextlib import nullcontext
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import select
import signal
import stat
import sys
import time

BASE=Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-20261207')
CONTROL=BASE/'control'
SOURCE=CONTROL/'product-r2'
DEPS=CONTROL/'python14'
WEBSITE=BASE/'website'
CHECKER=BASE.parent/'native-first-delivery-checker-20261207'
MANIFEST=CONTROL/'website-startup.json'
HASH=re.compile(r'[0-9a-f]{64}\Z')
PYTHON_SHA='b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700'
INPUTS={'setup.json','startup-requests.json','resource-observation.json','authorization-request.json',
        'acceptance-cases.json','checker-review.json','checker-deployment.json'}
STOP=False


def require(value):
    if not value:raise ValueError('original fixed website startup unresolved')


def sha(raw):return hashlib.sha256(raw).hexdigest()


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def parse(raw):
    def pairs(rows):
        out={}
        for k,v in rows:require(k not in out);out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:require(False))


def directory(path):
    for part in reversed((path,*path.parents)):require(stat.S_ISDIR(part.lstat().st_mode))


def read(path,limit=1048576):
    directory(path.parent);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid in (0,1000)
            and not before.st_mode&0o022 and before.st_size<=limit)
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(limit+1)
        keys=('st_dev','st_ino','st_mode','st_uid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
        require(len(raw)==before.st_size and all(getattr(before,k)==getattr(os.fstat(fd),k)==getattr(path.lstat(),k) for k in keys))
        return raw
    finally:os.close(fd)


def python_namespace_contract(uid_map, gid_map, mountinfo):
    """Only the actual fixed single-ID map and RO Python bind, not generic overflow ownership."""
    def mapped(raw):
        require(type(raw) is bytes and 0 < len(raw) <= 4096)
        rows = raw.decode('ascii').splitlines()
        require(len(rows) == 1)
        fields = rows[0].split()
        require(len(fields) == 3 and all(x.isascii() and x.isdecimal() for x in fields))
        return [int(x) for x in fields]
    require(mapped(uid_map) == mapped(gid_map) == [1000, 0, 1])
    require(type(mountinfo) is bytes and 0 < len(mountinfo) <= 1048576)
    rows = mountinfo.decode('ascii').splitlines();require(len(rows) <= 4096)
    matches = []
    for row in rows:
        parts = row.split(' - ');require(len(parts) == 2)
        left, right = parts[0].split(), parts[1].split()
        require(len(left) >= 6 and len(right) == 3)
        if left[4] == '/usr/bin/python3.14':
            options = left[5].split(',')
            require('ro' in options and 'rw' not in options)
            matches.append(row)
    require(len(matches) == 1)


def fixed_python():
    """Read exactly the pinned binary; ordinary source readers retain their owner checks.

    Outer deployment still verifies host root ownership. The sole extra case is
    the measured original user namespace's unmapped host owner, independently
    bound to the literal RO mount and the complete installed binary SHA.
    """
    import stat
    path = Path('/usr/bin/python3.14');limit = 32 * 1024 * 1024
    for parent in (path.parent, *path.parent.parents):
        info = parent.lstat()
        require(stat.S_ISDIR(info.st_mode) and info.st_uid in (0, 1000) and not info.st_mode & 0o022)
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o022
                and 0 < info.st_size <= limit and info.st_uid in (0, 1000, 65534))
        with os.fdopen(fd, 'rb', closefd=False) as stream:raw = stream.read(limit + 1)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_uid, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        require(len(raw) == info.st_size and identity(info) == identity(os.fstat(fd)) == identity(path.lstat())
                and hashlib.sha256(raw).hexdigest() == PYTHON_SHA)
        if info.st_uid == 65534:
            def proc(name, maximum):
                require(name in ('uid_map', 'gid_map', 'mountinfo'))
                handle = os.open('/proc/self/' + name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
                try:
                    require(stat.S_ISREG(os.fstat(handle).st_mode))
                    with os.fdopen(handle, 'rb', closefd=False) as stream:value = stream.read(maximum + 1)
                    require(len(value) <= maximum);return value
                finally:os.close(handle)
            python_namespace_contract(proc('uid_map', 4096), proc('gid_map', 4096), proc('mountinfo', 1048576))
            require(identity(info) == identity(os.fstat(fd)) == identity(path.lstat()))
        return raw
    finally:os.close(fd)


def save(name,value):
    require(name in ('session-intent.json','layout-ready.json','recovery-gate.json','session-result.json'))
    directory(WEBSITE);info=WEBSITE.stat();require(info.st_uid==1000 and not info.st_mode&0o077)
    with os.fdopen(os.open(WEBSITE/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600),'wb') as f:
        f.write(canonical(value));f.flush();os.fsync(f.fileno())
    fd=os.open(WEBSITE,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)


def stamp(value):return datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()


def frozen_tree(root,pin,filename,allowed_prefixes):
    raw=read(CONTROL/filename);require(sha(raw)==pin);value=parse(raw)
    require(type(value) is dict and set(value)=={'format','sha256'} and value['format']=='native-website-payload/1'
        and type(value['sha256']) is dict and 0<len(value['sha256'])<=4096)
    total=0
    for name,expected in value['sha256'].items():
        require(type(name) is str and name==Path(name).as_posix() and not Path(name).is_absolute()
            and '..' not in Path(name).parts and not name.endswith(('.pth','.pyc'))
            and any(name==prefix or name.startswith(prefix+'/') for prefix in allowed_prefixes)
            and type(expected) is str and HASH.fullmatch(expected))
        if root==DEPS and name.endswith('.so'):
            require(name=='rpds/rpds.cpython-314-x86_64-linux-gnu.so')
        data=read(root/name,32*1024*1024);total+=len(data);require(total<=128*1024*1024 and sha(data)==expected)
    actual=set();count=0
    for path in root.rglob('*'):
        count+=1;require(count<=8192);info=path.lstat()
        require(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode))
        if stat.S_ISREG(info.st_mode):actual.add(path.relative_to(root).as_posix())
    require(actual==set(value['sha256']))
    return raw


def gate(startup_pin,records_pin,end):
    require(stat.S_ISFIFO(os.fstat(0).st_mode))
    raw=bytearray();limit=min(time.monotonic()+60,end)
    while b'\n' not in raw:
        require(not STOP and time.monotonic()<limit)
        if not select.select([0],[],[],min(.1,limit-time.monotonic()))[0]:continue
        data=os.read(0,4097-len(raw));require(data);raw.extend(data);require(len(raw)<=4096)
    require(raw.endswith(b'\n') and raw.count(b'\n')==1 and not STOP and time.monotonic()<limit)
    value=parse(bytes(raw[:-1]));require(type(value) is dict and set(value)=={'format','startup_sha256','service_records_sha256','recovery_review_sha256'}
        and value['format']=='native-website-recovery-binding/1' and value['startup_sha256']==startup_pin
        and value['service_records_sha256']==records_pin and type(value['recovery_review_sha256']) is str
        and HASH.fullmatch(value['recovery_review_sha256']))
    save('recovery-gate.json',value)
    require(not STOP and time.monotonic()<limit)
    return value


def main(pin):
    require(sys.platform=='linux' and os.getuid()==1000 and sys.version_info[:2]==(3,14)
        and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
        and type(pin) is str and HASH.fullmatch(pin))
    # FD3 is a manager-owned capability pipe, not stdout/logs or a file path.
    require(stat.S_ISFIFO(os.fstat(3).st_mode) and fcntl.fcntl(3,fcntl.F_GETFL)&os.O_ACCMODE==os.O_WRONLY)
    os.set_inheritable(3,False)
    require(sha(fixed_python())==PYTHON_SHA)
    raw=read(MANIFEST);require(sha(raw)==pin);config=parse(raw)
    require(type(config) is dict and set(config)=={'format','entry_sha256','source_manifest_sha256','dependency_manifest_sha256',
        'inputs_sha256','unit_observation_sha256','service_review_sha256','native_review_sha256','native_wrapper_sha256','created_at','expires_at'}
        and config['format']=='native-website-startup/1' and type(config['inputs_sha256']) is dict
        and set(config['inputs_sha256'])==INPUTS and sha(read(Path(__file__).absolute()))==config['entry_sha256'])
    for k,v in config.items():
        if k.endswith('_sha256') and k!='inputs_sha256':require(type(v) is str and HASH.fullmatch(v))
    require(0<stamp(config['expires_at'])-stamp(config['created_at'])<=900
        and stamp(config['created_at'])<=time.time()<stamp(config['expires_at']))
    unit_raw=read(BASE/'service/service-unit-observation.json')
    require(sha(unit_raw)==config['unit_observation_sha256'])
    require(stamp(config['expires_at'])<=stamp(parse(unit_raw)['expires_at']))
    end=time.monotonic()+stamp(config['expires_at'])-time.time()
    inputs={name:read(CONTROL/name,1048576) for name in INPUTS}
    require(all(sha(data)==config['inputs_sha256'][name] for name,data in inputs.items()))
    resources=parse(inputs['resource-observation.json'])
    original_authorization=parse(inputs['authorization-request.json'])
    require(stamp(resources['observed_at'])<=time.time()<stamp(resources['expires_at'])
        and stamp(config['expires_at'])<=stamp(resources['expires_at'])
        and stamp(config['expires_at'])<=stamp(original_authorization['payload']['expires_at']))
    frozen_tree(SOURCE,config['source_manifest_sha256'],'website-source-pins-r2.json',('framework','scripts','schemas','templates','apps'))
    frozen_tree(DEPS,config['dependency_manifest_sha256'],'website-dependency-pins.json',
        ('attr','attrs','jsonschema','jsonschema_specifications','referencing','rpds','typing_extensions.py',
         'attrs-25.4.0.dist-info','jsonschema-4.19.2.dist-info','jsonschema_specifications-2023.12.1.dist-info',
         'referencing-0.36.2.dist-info','rpds_py-0.27.1.dist-info','typing_extensions-4.15.0.dist-info'))
    require(not os.path.lexists(WEBSITE/'session-intent.json'))
    save('session-intent.json',dict(format='native-website-session-intent/1',startup_sha256=pin,phase='attempted'))
    sys.path[:0]=[str(DEPS),str(SOURCE)]
    # Actual product imports only inside the separately reviewed service domain.
    from framework.lite.native_startup import read_native_startup
    from framework.lite.native_user_service import open_native_user_service_console
    from framework.lite.native_capture import NativeCaptureBridge
    from framework.lite.native_check_driver import ProtectedCheckerCaller
    from framework.adapters.native_service_recovery import NativeServiceRecoveryFactory
    from framework.adapters import native_cgroup
    from framework.lite.native_install import BOOTSTRAP_ID
    startup=read_native_startup(original_setup_bytes=inputs['setup.json'],setup_sha256=sha(inputs['setup.json']),
        original_requests_bytes=inputs['startup-requests.json'],requests_sha256=sha(inputs['startup-requests.json']),
        resource_observation_bytes=inputs['resource-observation.json'],resource_observation_sha256=sha(inputs['resource-observation.json']))
    registered=parse(inputs['startup-requests.json'])['requests'][1]['payload']
    bridge=NativeCaptureBridge(project_root=BASE/'project',export_root=CHECKER/'captures',oracle_bytes=inputs['acceptance-cases.json'],
        checker_domain_review_bytes=inputs['checker-review.json'],checker_domain_review_sha256=sha(inputs['checker-review.json']))
    caller=ProtectedCheckerCaller(original_deployment_bytes=inputs['checker-deployment.json'],expected_sha256=sha(inputs['checker-deployment.json']))
    require(not STOP and time.monotonic()<end)
    # nullcontext does not establish admission; the original external manager's
    # exact reviewed service lifetime already encloses this entry and children.
    with open_native_user_service_console(unit_observation_sha256=config['unit_observation_sha256'],
            service_review_sha256=config['service_review_sha256'],original_setup_bytes=inputs['setup.json'],
            expected_sha256=sha(inputs['setup.json']),asset_root=SOURCE/'apps/resource-console',serving_boundary=nullcontext(),
            host_id=registered['host']['id'],selection=startup['selection'],worker=startup['worker'],port=18743,
            deployment=dict(operation_id='console:'+BOOTSTRAP_ID+':native:launch',review_sha256=config['native_review_sha256'],wrapper_sha256=config['native_wrapper_sha256'])) as session:
        records={name:sha(read(native_cgroup.SERVICE_RECORDS/(name+'.json'))) for name in native_cgroup.SERVICE_FILES}
        ready=dict(format='native-website-layout-ready/1',startup_sha256=pin,service_records_sha256=sha(canonical(records)),records=records)
        save('layout-ready.json',ready);print(canonical(ready).decode(),flush=True)
        bound=gate(pin,ready['service_records_sha256'],end)
        os.close(0)  # One external binding only; never accept another command/frame.
        factory=NativeServiceRecoveryFactory(review_path=CONTROL/'recovery-review.json',review_sha256=bound['recovery_review_sha256'],evidence_root=CONTROL/'recovery-evidence')
        session.configure_check_driver(bridge=bridge,caller=caller,recovery_factory=factory)
        require(not STOP and time.monotonic()<end)
        url=(session.take_url()+'\n').encode();require(len(url)<=512 and os.write(3,url)==len(url));os.close(3)
        polls=0;authorization_bound=False
        while not STOP and polls<4096 and time.monotonic()<end:
            require(read(MANIFEST)==raw)
            current=session.describe().get('flow')
            if current and current['registration']['status']=='committed' and not authorization_bound:
                session.provide_authorization(handle=current['handle'],original_request=original_authorization)
                authorization_bound=True  # Original request persisted; no Store grant committed here.
            if not session.serve_once(timeout_seconds=min(.25,end-time.monotonic())):break
            polls+=1
        session.request_stop()
    require(read(MANIFEST)==raw and all(read(CONTROL/name,1048576)==data for name,data in inputs.items()))
    save('session-result.json',dict(format='native-website-session-result/1',startup_sha256=pin,polls=polls,
        state='listener_closed',stop_requested=STOP,writer_stop_confirmed=False,engineering_accepted=False))
    return 0


def stopping(*_):
    global STOP
    STOP=True


if __name__=='__main__':
    signal.signal(signal.SIGTERM,stopping);signal.signal(signal.SIGINT,stopping)
    try:
        require(len(sys.argv)==2);raise SystemExit(main(sys.argv[1]))
    except Exception as error:
        # Preserve original intent/layout/gate and component journals. No retry,
        # alternate root, grant renewal, service generation or cleaned claim.
        print(json.dumps(dict(format='native-website-startup-error/1',state='unknown',error_type=type(error).__name__,engineering_accepted=False)),flush=True)
        raise SystemExit(2)
