"""Owned Ubuntu cgroup primitives for the fixed native task (SOURCE only).

This is NOT execution admission. Its fixed outside-repository entry remains
unconfigured by default. The trusted foreground must register the original identity before
calling it. No provider launch, systemd/DBus call, parent-controller change,
Store transition, recovery signature or external-effects assertion occurs here.

A completed receipt proves only observations about this original child domain.
It does not prove that candidate code could not escape it. In particular it MUST
NOT be converted to RecoveryController's sealed_and_stopped observation until
the exact launcher has independent evidence excluding cgroup migration, DBus,
inherited control descriptors and other writers. ProcessExecutor may SIGKILL its
wrapper: that leaves the original intent unresolved, never an implicit retry.
"""
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import resource
import select
import signal
import stat
import subprocess
import sys
import time

PARENT = Path('/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice')
RELATIVE_PARENT = '/user.slice/user-1000.slice/user@1000.service/app.slice'
HASH = re.compile(r'[0-9a-f]{64}\Z')
RELEASE = b'V4-NATIVE-EXEC\n'
CGROUP_FILES = {'cgroup.procs', 'cgroup.events', 'cgroup.kill', 'pids.max', 'memory.max'}
MAX_RECORD = 65536
CODEX = '/home/ubuntu/.codex/packages/standalone/releases/0.174.0-x86_64-unknown-linux-musl/bin/codex'
BINARY_PINS = {
    CODEX: '3ad531ae35b6619a9a6545d8d337aefb6efe9a63c7595da813a2c1e837944c1f',
    '/usr/bin/bwrap': '523da3e7399044be5163aee6f57a77a6bef7454376e28f0a0627920bae1b76b6',
    CODEX.rsplit('/', 1)[0] + '/codex-code-mode-host': '97fccc459ee93f9592217edeb50b203165f7a30792d817afbe5759ce159c02b1',
}
CLI_ENV = {'HOME': '/home/ubuntu', 'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'TERM': 'dumb'}
BASE = Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-20261207')
SERVICE_UNIT = 'v4-native-first-delivery-20261207.service'
SERVICE_RELATIVE = RELATIVE_PARENT + '/' + SERVICE_UNIT
SERVICE_PARENT = PARENT / SERVICE_UNIT
SERVICE_SUPERVISOR = SERVICE_PARENT / 'supervisor'
SERVICE_RECORDS = BASE / 'service'
SERVICE_FILES = ('service-unit-observation','service-layout-intent','service-leaf-created','service-layout-observed')
SERVICE_PROPERTIES = {'LoadState':'loaded','ActiveState':'active','SubState':'running','Delegate':'yes',
    'KillMode':'control-group','TasksMax':'96','MemoryMax':'2684354560','RuntimeMaxUSec':'15min',
    'TimeoutStopUSec':'8s','Type':'exec','LimitFSIZE':'1048576'}
WRAPPER = BASE / 'control' / 'native_cgroup.py'
CONFIG = BASE / 'control' / 'launch.json'
REVIEW = BASE / 'control' / 'launch-review.json'
PYTHON = '/usr/bin/python3.14'
PYTHON_SHA = 'b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700'
PROMPT_SHA = '5ea5fc544fa94cab35f34ac2318160c48bc5991c41005480b021e5d3ffd0d249'
STOP_REQUESTED = False


def request_stop(signum, frame):
    # Never raise asynchronously across fork/owned-PID registration.
    global STOP_REQUESTED
    STOP_REQUESTED = True


def fixed_argv(workspace):
    """Original limited Codex policy, NEW exact registered workspace.

    This carries the old policy syntax; it does not transfer historical canary
    admission to the new cgroup domain. No browser-controlled argv or shell.
    """
    work = Path(workspace)
    require(work.is_absolute() and '..' not in work.parts and '\0' not in str(work))
    policy = {
        'default_permissions': 'v4native',
        'permissions.v4native.filesystem': {':minimal': 'read', str(work): 'write', CODEX: 'read'},
        'permissions.v4native.network.enabled': False,
        'approval_policy': 'never',
        'shell_environment_policy.inherit': 'none',
        'shell_environment_policy.set': {'HOME': str(work / 'home'), 'PATH': '/usr/bin:/bin',
                                        'LANG': 'C.UTF-8', 'TMPDIR': str(work / 'tmp')},
        'allow_login_shell': False,
    }
    argv = [CODEX]
    for key, value in policy.items():
        text = ('{' + ','.join(json.dumps(k) + '=' + json.dumps(v) for k, v in value.items()) + '}'
                if isinstance(value, dict) else json.dumps(value))
        argv += ['-c', key + '=' + text]
    for feature in ('shell_snapshot', 'shell_snapshot_v2', 'hooks', 'codex_hooks', 'plugin_hooks',
                    'plugins', 'apps', 'browser_use', 'computer_use', 'js_repl', 'code_mode', 'multi_agent_v2'):
        argv += ['-c', 'features.' + feature + '=false']
    argv += ['-c', 'features.code_mode_host=true', '-c', 'agents.enabled=false', '-c', 'web_search="disabled"',
             'exec', '--ignore-user-config', '--ignore-rules', '--ephemeral', '--strict-config',
             '--skip-git-repo-check', '--color', 'never', '--json', '-C', str(work), '-']
    return argv


def verify_binaries():
    for path, expected in BINARY_PINS.items():
        directory(Path(path).parent)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and info.st_size <= 256 * 1024 * 1024)
            value = hashlib.sha256()
            while True:
                raw = os.read(fd, 1048576)
                if not raw:
                    break
                value.update(raw)
            require(value.hexdigest() == expected)
        finally:
            os.close(fd)


def require(value):
    if not value:
        raise ValueError('original native cgroup boundary not established')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def strict_json(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value)
            value[key] = item
        return value
    def bad_constant(_):
        raise ValueError('non-finite receipt value')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=bad_constant)


def exact(left, right):
    # Python equality aliases True/1 and False/0; receipt bytes must not.
    return canonical(left) == canonical(right)


def events(raw):
    require(type(raw) is bytes and len(raw) <= 8192)
    fields = {}
    for line in raw.splitlines():
        parts = line.split()
        require(len(parts) == 2 and parts[0] not in fields)
        fields[parts[0]] = parts[1]
    require(set(fields) == {b'populated', b'frozen'}
            and all(value in (b'0', b'1') for value in fields.values()))
    return fields


def expiry(value):
    require(type(value) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', value))
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()


def identity(value):
    return {'device': value.st_dev, 'inode': value.st_ino}


def service_identity(value):
    """Exact new service generation, NEVER a reinterpretation of v1 app.slice."""
    require(type(value) is dict and set(value)=={'format','unit','invocation_id','boot_id','main_pid',
        'main_start_ticks','unit_identity','supervisor_identity','expires_at','review_sha256','records_sha256'})
    require(value['format']=='native-user-service-generation/1' and value['unit']==SERVICE_UNIT
        and type(value['invocation_id']) is str and re.fullmatch('[0-9a-f]{32}',value['invocation_id'])
        and type(value['boot_id']) is str and re.fullmatch('[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}',value['boot_id']))
    require(all(type(value[k]) is int and value[k]>0 for k in ('main_pid','main_start_ticks')) and value['main_pid']>1)
    for key in ('unit_identity','supervisor_identity'):
        require(type(value[key]) is dict and set(value[key])=={'device','inode'}
            and all(type(v) is int and v>0 for v in value[key].values()))
    require(type(value['review_sha256']) is str and HASH.fullmatch(value['review_sha256'])
        and type(value['records_sha256']) is dict and set(value['records_sha256'])==set(SERVICE_FILES)
        and all(type(v) is str and HASH.fullmatch(v) for v in value['records_sha256'].values()))
    expiry(value['expires_at'])
    return value


def service_records(service, raw):
    """Pure exact original layout/readback checks; hashes do not admit an OS."""
    service_identity(service)
    require(type(raw) is dict and set(raw)==set(SERVICE_FILES)
        and all(type(data) is bytes and len(data)<=MAX_RECORD and sha(data)==service['records_sha256'][name]
                for name,data in raw.items()))
    unit,intent,created,observed=(strict_json(raw[name]) for name in SERVICE_FILES)
    require(set(unit)=={'format','unit','invocation_id','boot_id','control_group','main_pid','main_start_ticks',
        'unit_identity','created_at','expires_at','review_sha256','properties_stdout','properties_stderr','properties_exit_code'}
        and unit['format']=='native-user-service-unit/1' and unit['control_group']==SERVICE_RELATIVE
        and all(exact(unit[k],service[k]) for k in ('unit','invocation_id','boot_id','main_pid','main_start_ticks',
                                                  'unit_identity','expires_at','review_sha256'))
        and 0<expiry(unit['expires_at'])-expiry(unit['created_at'])<=900
        and type(unit['properties_exit_code']) is int and unit['properties_exit_code']==0
        and unit['properties_stderr']=='' and type(unit['properties_stdout']) is str)
    props={}
    for line in unit['properties_stdout'].splitlines():
        key,value=line.split('=',1);require(key not in props);props[key]=value
    require(all(props.get(k)==v for k,v in SERVICE_PROPERTIES.items())
        and props.get('InvocationID')==service['invocation_id'] and props.get('ControlGroup')==SERVICE_RELATIVE
        and props.get('MainPID')==str(service['main_pid']) and set(props.get('DelegateControllers','').split())=={'memory','pids'})
    expected=dict(format='native-user-service-layout-intent/1',unit_observation_sha256=sha(raw[SERVICE_FILES[0]]),
        invocation_id=service['invocation_id'],boot_id=service['boot_id'],unit_identity=service['unit_identity'],
        supervisor=str(SERVICE_SUPERVISOR),pid=service['main_pid'],start_ticks=service['main_start_ticks'])
    require(exact(intent,expected))
    require(exact(created,dict(format='native-user-service-leaf-created/1',
        intent_sha256=sha(raw[SERVICE_FILES[1]]),unit_identity=service['unit_identity'],
        supervisor_identity=service['supervisor_identity'])))
    require(type(observed) is dict and set(observed)=={'format','intent_sha256','unit_identity','supervisor_identity',
        'created_sha256','pid','start_ticks','invocation_id','boot_id','unit_procs','supervisor_procs','membership','subtree_control'}
        and observed['format']=='native-user-service-layout-observed/1' and observed['intent_sha256']==sha(raw[SERVICE_FILES[1]])
        and observed['created_sha256']==sha(raw[SERVICE_FILES[2]])
        and all(exact(observed[k],service[k]) for k in ('unit_identity','supervisor_identity','invocation_id','boot_id'))
        and type(observed['pid']) is int and observed['pid']==service['main_pid']
        and type(observed['start_ticks']) is int and observed['start_ticks']==service['main_start_ticks']
        and observed['unit_procs']=='' and observed['supervisor_procs']==str(service['main_pid'])+'\n'
        and observed['membership']=='0::'+SERVICE_RELATIVE+'/supervisor\n'
        and type(observed['subtree_control']) is str and set(observed['subtree_control'].split())=={'memory','pids'})
    return raw


def launch_expiry(registration):
    end=expiry(registration['expires_at'])
    if version(registration)==2:end=min(end,expiry(registration['service']['expires_at']))
    return end


def kernel_read(path, limit=8192):
    """Bounded proc/cgroup read: virtual files report size zero, not regular bytes."""
    directory(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd);require(stat.S_ISREG(before.st_mode))
        raw=os.read(fd,limit+1);require(len(raw)<=limit and identity(before)==identity(path.lstat()))
        return raw
    finally:os.close(fd)


def service_live(service):
    """Same original generation and supervisor leaf, no DBus or implicit move."""
    service_identity(service)
    raw={name:read_regular(SERVICE_RECORDS/(name+'.json')) for name in SERVICE_FILES}
    service_records(service,raw)
    require(kernel_read(Path('/proc/sys/kernel/random/boot_id'),64)==(service['boot_id']+'\n').encode()
        and identity(directory(SERVICE_PARENT).stat())==service['unit_identity']
        and identity(directory(SERVICE_SUPERVISOR).stat())==service['supervisor_identity']
        and process_start(service['main_pid'])==service['main_start_ticks']
        and kernel_read(Path('/proc')/str(service['main_pid'])/'cgroup')==('0::'+SERVICE_RELATIVE+'/supervisor\n').encode()
        and kernel_read(Path('/proc')/str(os.getpid())/'cgroup')==('0::'+SERVICE_RELATIVE+'/supervisor\n').encode()
        and kernel_read(SERVICE_PARENT/'cgroup.procs')==b'')
    require(set(kernel_read(SERVICE_PARENT/'cgroup.subtree_control').split())=={b'memory',b'pids'})
    return raw


def version(registration):
    return 2 if registration.get('format')=='native-cgroup-registration/2' else 1


def domain_parent(registration):
    return SERVICE_PARENT if version(registration)==2 else PARENT


def relative_parent(registration):
    return SERVICE_RELATIVE if version(registration)==2 else RELATIVE_PARENT


def directory(path):
    path = Path(path)
    require(path.is_absolute())
    for ancestor in reversed((path, *path.parents)):
        require(stat.S_ISDIR(ancestor.lstat().st_mode))
    return path


def read_regular(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= MAX_RECORD)
        raw = os.read(fd, MAX_RECORD + 1)
        require(len(raw) <= MAX_RECORD and identity(os.stat(path, follow_symlinks=False)) == identity(info))
        return raw
    finally:
        os.close(fd)


def save_new(root, name, value):
    """Intent is irreversible; a failed write/fsync never permits an OS effect."""
    require(re.fullmatch(r'[a-z0-9-]+\.json', name))
    root = directory(root)
    raw = canonical(value)
    require(len(raw) <= MAX_RECORD)
    fd = os.open(root / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        with os.fdopen(fd, 'wb', closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)
    parent = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return sha(raw)


def process_start(pid):
    require(type(pid) is int and pid > 1)
    # Only an owned PID is passed here; no process enumeration or environments.
    raw = Path('/proc', str(pid), 'stat').read_bytes()
    require(len(raw) <= 4096)
    fields = raw.rsplit(b')', 1)[1].split()
    return int(fields[19])


def validate_registration(value):
    require(type(value) is dict and value.get('format') in ('native-cgroup-registration/1','native-cgroup-registration/2'))
    require(set(value) == {
        'format', 'invocation_id', 'binding_sha256', 'intent_sha256',
        'authority', 'parent_identity', 'review_sha256', 'workspace', 'prompt_sha256', 'expires_at'}
        | ({'service'} if version(value)==2 else set()))
    if version(value)==2:
        service_identity(value['service']);require(exact(value['parent_identity'],value['service']['unit_identity']))
    require(type(value['invocation_id']) is str and re.fullmatch(r'inv-[0-9a-f]{64}', value['invocation_id']))
    for key in ('binding_sha256', 'intent_sha256', 'review_sha256', 'prompt_sha256'):
        require(type(value[key]) is str and HASH.fullmatch(value[key]))
    require(value['prompt_sha256'] == PROMPT_SHA)
    parent = value['parent_identity']
    require(type(parent) is dict and set(parent) == {'device', 'inode'}
            and all(type(v) is int and v > 0 for v in parent.values()))
    auth = value['authority']
    require(type(auth) is dict and set(auth) == {'assignment_id', 'workspace_id', 'epoch', 'token'})
    require(all(type(auth[k]) is int and auth[k] > 0 for k in ('epoch', 'token')))
    require(all(type(auth[k]) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', auth[k])
                for k in ('assignment_id', 'workspace_id')))
    work = value['workspace']
    require(type(work) is str and Path(work).is_absolute() and '..' not in Path(work).parts
            and '\0' not in work and len(work.encode()) <= 4096
            and Path(work).parts[-3:] == ('.ai-org', 'workspaces', auth['workspace_id']))
    expiry(value['expires_at'])  # Historical observations may be read after expiry.
    return 'v4-native-' + value['invocation_id'][4:]


def wait_release(fd, *, seconds=5):
    """Exact frame AND EOF required. Parent loss before release cannot exec.

    Parent death after a complete valid release may still race child exec; only
    original-domain reconciliation can resolve that outcome.
    """
    require(type(seconds) in (int, float) and 0 < seconds <= 5)
    end = time.monotonic() + seconds
    data = b''
    while time.monotonic() < end:
        readable, _, _ = select.select([fd], [], [], max(0, end - time.monotonic()))
        if not readable:
            return False
        chunk = os.read(fd, len(RELEASE) + 1 - len(data))
        if not chunk:
            return data == RELEASE
        data += chunk
        if len(data) > len(RELEASE) or not RELEASE.startswith(data):
            return False
    return False


class OwnedCgroup:
    """One registered domain, never a shared-parent or arbitrary-PID controller.

    The trusted caller supplies an already protected evidence directory. A
    source hash/review pointer is correlation, not self-generated permission.
    Product caller SOURCE exists through UbuntuNativeLauncher's explicit cgroup
    deployment branch; no live deployment or execution admission is established.
    """
    def __init__(self, registration, *, registration_sha256, record_root):
        self.name = validate_registration(registration)
        require(sha(canonical(registration)) == registration_sha256)
        self.registration = json.loads(canonical(registration))
        self.pin = registration_sha256
        self.root = directory(record_root)
        parent=domain_parent(registration)
        require(self.root != parent and parent not in self.root.parents)
        self.path = parent / self.name
        self.fd = None
        self.domain_identity = None
        self.pid = None
        self.start = None
        self.wait_status = None
        self._fork_owned = False
        self._deadline = None

    def _platform(self):
        require(sys.platform == 'linux' and os.getuid() == 1000)
        require(identity(directory(domain_parent(self.registration)).stat()) == self.registration['parent_identity'])
        if version(self.registration)==2:service_live(self.registration['service'])

    def _same(self):
        require(self.fd is not None and self.domain_identity is not None)
        require(identity(os.fstat(self.fd)) == self.domain_identity
                and identity(self.path.lstat()) == self.domain_identity
                and stat.S_ISDIR(self.path.lstat().st_mode))

    def _read(self, name):
        require(name in CGROUP_FILES)
        self._same()
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=self.fd)
        try:
            data = os.read(fd, 8193)
            require(len(data) <= 8192)
            return data
        finally:
            os.close(fd)

    def _write(self, name, raw):
        require(name in {'cgroup.procs', 'cgroup.kill', 'pids.max', 'memory.max'})
        if version(self.registration)==2:self._platform()
        self._same()
        fd = os.open(name, os.O_WRONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=self.fd)
        try:
            require(os.write(fd, raw) == len(raw))
        finally:
            os.close(fd)

    def create(self):
        self._platform()
        require(not STOP_REQUESTED)
        end=launch_expiry(self.registration)
        remaining = end - time.time()
        require(remaining > 0)
        self._deadline = time.monotonic() + min(240, remaining)
        if version(self.registration)==2:
            for name,raw in service_live(self.registration['service']).items():
                # New service records are canonical producer bytes; no legacy
                # property/readback is silently normalized into this version.
                require(canonical(strict_json(raw))==raw)
                save_new(self.root,name+'.json',strict_json(raw))
        save_new(self.root, 'domain-intent.json', dict(format='native-cgroup-intent/'+str(version(self.registration)),
            registration=self.registration, registration_sha256=self.pin, name=self.name))
        # O_EXCL journal precedes exclusive mkdir. An existing path is never
        # adopted, even if empty or apparently owned by this UID.
        self.path.mkdir()
        self.fd = os.open(self.path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        self.domain_identity = identity(os.fstat(self.fd))
        self._same()
        save_new(self.root, 'domain-created.json', dict(identity=self.domain_identity, name=self.name))
        save_new(self.root, 'limits-intent.json', {'pids.max': 64, 'memory.max': 2147483648})
        self._write('pids.max', b'64\n')
        self._write('memory.max', b'2147483648\n')
        require(self._read('pids.max') == b'64\n' and self._read('memory.max') == b'2147483648\n')
        save_new(self.root, 'limits-observed.json', {'pids.max': '64\n', 'memory.max': '2147483648\n'})

    def _bind_blocked_child(self):
        """PID comes only from this instance's successful os.fork return."""
        require(self._fork_owned and self.pid is not None and self.start is None)
        pid = self.pid
        self.start = process_start(pid)
        save_new(self.root, 'join-intent.json', dict(pid=pid, start_ticks=self.start, identity=self.domain_identity))
        self._write('cgroup.procs', str(pid).encode() + b'\n')
        membership = Path('/proc', str(pid), 'cgroup').read_bytes()
        require(len(membership) <= 8192 and process_start(pid) == self.start)
        require(membership == ('0::' + relative_parent(self.registration) + '/' + self.name + '\n').encode())
        require(self._read('cgroup.procs') == str(pid).encode() + b'\n')
        save_new(self.root, 'joined.json', dict(pid=pid, start_ticks=self.start,
            identity=self.domain_identity, membership=membership.decode('ascii')))

    def spawn_fixed(self, *, prompt_sha256):
        """Trusted registered product caller; not deployed/admitted by this source.

        stdin/stdout/stderr must be the original ProcessExecutor-owned streams.
        stdin is its regular prompt file: verify bytes without changing offset.
        No caller-supplied command or pre-exec callback is accepted.
        """
        self._same()
        require(not STOP_REQUESTED)
        require(self.pid is None and prompt_sha256 == self.registration['prompt_sha256'])
        require(self._deadline is not None and time.monotonic() < self._deadline
                and time.time() < launch_expiry(self.registration))
        info = os.fstat(0)
        require(stat.S_ISREG(info.st_mode) and info.st_size <= 65536)
        require(sha(os.pread(0, 65537, 0)) == prompt_sha256)
        work = directory(self.registration['workspace'])
        require(work != self.root and work not in self.root.parents and self.root not in work.parents)
        verify_binaries()
        argv = fixed_argv(str(work))
        save_new(self.root, 'fork-intent.json', dict(argv_sha256=sha(canonical(argv)), prompt_sha256=prompt_sha256))
        require(not STOP_REQUESTED and time.monotonic() < self._deadline)
        read_fd, write_fd = os.pipe2(os.O_CLOEXEC)
        blocked = {signal.SIGTERM, signal.SIGINT, signal.SIGHUP}
        previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, blocked)
        try:
            pid = os.fork()
        except BaseException:
            os.close(read_fd)
            os.close(write_fd)
            signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
            raise
        if pid == 0:
            try:
                os.close(write_fd)
                # Do not carry parent cgroup or evidence descriptors into the
                # gate, CLI or its tools. Only stdio and this read-only pipe.
                if read_fd != 3:
                    os.dup2(read_fd, 3, inheritable=False)
                    os.close(read_fd)
                upper = resource.getrlimit(resource.RLIMIT_NOFILE)[1]
                require(upper != resource.RLIM_INFINITY and 4 <= upper <= 1048576)
                os.closerange(4, upper)
                for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
                    signal.signal(sig, signal.SIG_DFL)
                signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
                if not wait_release(3):
                    os._exit(125)
                os.close(3)
                if time.time() >= launch_expiry(self.registration):
                    os._exit(125)
                os.chdir(work)
                os.execve(CODEX, argv, dict(CLI_ENV))
            except BaseException:
                os._exit(126)
        # No asynchronous raising signal handler is installed: ownership is
        # registered immediately before any operation that may fail.
        self.pid = pid
        self._fork_owned = True
        signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
        os.close(read_fd)
        try:
            self._bind_blocked_child()
            owned_write_fd = write_fd
            write_fd = None
            self.release(owned_write_fd)
        finally:
            if write_fd is not None:
                os.close(write_fd)  # EOF: child may not execute the CLI.
        return pid

    def release(self, write_fd):
        try:
            self._same()
            require(not STOP_REQUESTED)
            require(self._fork_owned and self.pid is not None and process_start(self.pid) == self.start)
            require(self._read('cgroup.procs') == str(self.pid).encode() + b'\n')
            # This record denotes an attempted release; response loss is unknown.
            save_new(self.root, 'release-intent.json', dict(pid=self.pid, start_ticks=self.start))
            require(not STOP_REQUESTED and self._deadline is not None and time.monotonic() < self._deadline
                    and time.time() < launch_expiry(self.registration))
            require(os.write(write_fd, RELEASE) == len(RELEASE))
        finally:
            os.close(write_fd)

    def monitor(self):
        """Bounded owned-child wait, then original-domain stop even on CLI exit.

        Ordinary CLI exit is not a descendant stop. No repeated launch, no new
        deadline after restore. SIGKILL of this supervisor bypasses this method:
        preserved intent remains unknown and requires external reconciliation.
        """
        require(self._fork_owned and self.pid is not None and self._deadline is not None)
        try:
            while not STOP_REQUESTED and time.monotonic() < self._deadline and time.time() < launch_expiry(self.registration):
                pid, status = os.waitpid(self.pid, os.WNOHANG)
                if pid == self.pid:
                    self.wait_status = status
                    break
                time.sleep(min(.025, max(0, self._deadline - time.monotonic())))
        finally:
            self.stop_owned()
        return self.wait_status

    def stop_owned(self, *, seconds=5):
        """Only the same original child domain, including all its descendants.

        A timeout/OS error leaves intent without completion. Do not retry with
        another directory/ID. The caller must reconcile this original record.
        """
        require(type(seconds) in (int, float) and 0 < seconds <= 5)
        save_new(self.root, 'stop-intent.json', dict(identity=self.domain_identity, name=self.name))
        self._write('cgroup.kill', b'1\n')
        end = time.monotonic() + seconds
        raw = b''
        while time.monotonic() < end:
            raw = self._read('cgroup.events')
            fields = events(raw)
            if fields.get(b'populated') == b'0':
                break
            time.sleep(min(.025, max(0, end - time.monotonic())))
        else:
            raise ValueError('original child domain stop is unknown')
        # waitpid belongs to this wrapper's original fork child; a non-child
        # cannot be made owned by supplying a PID or merely seeing /proc absent.
        require(self._fork_owned and self.pid is not None)
        while self.wait_status is None and time.monotonic() < end:
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid == self.pid:
                self.wait_status = status
                break
            time.sleep(min(.025, max(0, end - time.monotonic())))
        require(self.wait_status is not None)
        self._same()
        require(self._read('cgroup.procs') == b'')
        save_new(self.root, 'empty-observed.json', dict(identity=self.domain_identity,
            events=raw.decode('ascii'), child_pid=self.pid, child_start_ticks=self.start,
            child_wait_status=self.wait_status))
        save_new(self.root, 'remove-intent.json', dict(identity=self.domain_identity, name=self.name))
        os.rmdir(self.path)  # A remaining nested cgroup fails closed, not recursive deletion.
        try:
            self.path.lstat()
        except FileNotFoundError:
            pass
        else:
            raise ValueError('original domain absence not observed')
        save_new(self.root, 'removed.json', dict(identity=self.domain_identity, name=self.name,
            original_domain_empty=True, original_domain_removed=True,
            writer_stop_confirmed=False, external_effects='unverified', execution_admitted=False))

    def close(self):
        """Close the observation FD only; not a stop, fence, retry or completion."""
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def observe_domain(root, *, registration_sha256):
    """Read the original receipt chain; never mint a recovery authorization."""
    root = directory(root)
    names = ('domain-intent', 'domain-created', 'limits-intent', 'limits-observed', 'fork-intent',
             'join-intent', 'joined', 'release-intent', 'stop-intent',
             'empty-observed', 'remove-intent', 'removed')
    raw = {name: read_regular(root / (name + '.json')) for name in names}
    values = {name: strict_json(data) for name, data in raw.items()}
    intent = values['domain-intent']
    registration = intent['registration']
    name = validate_registration(registration)
    require(exact(intent, dict(format='native-cgroup-intent/'+str(version(registration)), registration=registration,
        registration_sha256=registration_sha256, name=name)))
    require(sha(canonical(registration)) == registration_sha256)
    ident = values['domain-created']['identity']
    require(exact(values['domain-created'], dict(identity=ident, name=name)))
    require(type(ident) is dict and set(ident) == {'device', 'inode'}
            and all(type(v) is int and v > 0 for v in ident.values()))
    join = values['join-intent']
    require(set(join) == {'pid', 'start_ticks', 'identity'} and exact(join['identity'], ident)
            and type(join['pid']) is int and join['pid'] > 1
            and type(join['start_ticks']) is int and join['start_ticks'] > 0)
    require(exact(values['joined'], dict(**join, membership='0::' + relative_parent(registration) + '/' + name + '\n')))
    require(exact(values['release-intent'], dict(pid=join['pid'], start_ticks=join['start_ticks'])))
    for key in ('stop-intent', 'remove-intent'):
        require(exact(values[key], dict(identity=ident, name=name)))
    require(exact(values['limits-intent'], {'pids.max': 64, 'memory.max': 2147483648})
            and exact(values['limits-observed'], {'pids.max': '64\n', 'memory.max': '2147483648\n'}))
    require(exact(values['fork-intent'], dict(argv_sha256=sha(canonical(fixed_argv(registration['workspace']))),
                                        prompt_sha256=registration['prompt_sha256'])))
    empty = values['empty-observed']
    require(set(empty) == {'identity', 'events', 'child_pid', 'child_start_ticks', 'child_wait_status'}
            and exact(empty['identity'], ident) and exact(empty['child_pid'], join['pid'])
            and exact(empty['child_start_ticks'], join['start_ticks'])
            and type(empty['events']) is str
            and type(empty['child_wait_status']) is int and 0 <= empty['child_wait_status'] <= 65535
            and (os.WIFEXITED(empty['child_wait_status']) or os.WIFSIGNALED(empty['child_wait_status'])))
    require(events(empty['events'].encode('ascii'))[b'populated'] == b'0')
    require(exact(values['removed'], dict(identity=ident, name=name, original_domain_empty=True,
        original_domain_removed=True, writer_stop_confirmed=False,
        external_effects='unverified', execution_admitted=False)))
    if version(registration)==2:
        service_raw={name:read_regular(root/(name+'.json')) for name in SERVICE_FILES}
        service_records(registration['service'],service_raw);raw.update(service_raw)
    require(all(read_regular(root / (key + '.json')) == value for key, value in raw.items()))
    return dict(format='native-cgroup-observation/'+str(version(registration)), registration=registration,
        registration_sha256=registration_sha256, domain_identity=ident,
        evidence_sha256=sha(canonical({key: sha(value) for key, value in raw.items()})),
        original_domain_empty=True, original_domain_removed=True,
        writer_stop_confirmed=False, external_effects='unverified', execution_admitted=False)


def executor_configuration(raw):
    """Pure fixed ProcessExecutor kwargs; no registration writes or launch.

    This configuration has no invocation ID or self hash, avoiding a binding
    cycle. A trusted foreground supplies it AFTER the original Assignment is
    known, and separately reviews its exact bytes. UbuntuNativeLauncher.bind
    supplies the original claim fields; this SOURCE wiring is not deployment.
    """
    value = strict_json(raw)
    require(type(value) is dict and value.get('format') in ('native-cgroup-launch/1','native-cgroup-launch/2'))
    service_version=value['format']=='native-cgroup-launch/2'
    require(set(value) == {'format', 'operation_id', 'authority', 'workspace',
        'selection', 'work_package_id', 'baseline_sha', 'prompt_sha256', 'expires_at',
        'parent_identity', 'review_sha256', 'wrapper_sha256'} | ({'service'} if service_version else set()))
    for key in ('operation_id', 'work_package_id'):
        require(type(value[key]) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', value[key]))
    require(type(value['baseline_sha']) is str and re.fullmatch(r'[0-9a-f]{40}', value['baseline_sha']))
    require(type(value['wrapper_sha256']) is str and HASH.fullmatch(value['wrapper_sha256']))
    selection = value['selection']
    require(type(selection) is dict and selection.get('adapter_id') == 'codex'
            and selection.get('agent_tool') == 'codex')
    require(selection.get('model') is None)  # No caller-selected model/CLI flags in this first slice.
    provisional = dict(format='native-cgroup-registration/'+('2' if service_version else '1'), invocation_id='inv-' + '0' * 64,
        binding_sha256='0' * 64, intent_sha256='0' * 64,
        **{key: value[key] for key in ('authority', 'workspace', 'prompt_sha256', 'expires_at',
                                     'parent_identity', 'review_sha256')})
    if service_version:provisional['service']=value['service']
    validate_registration(provisional)
    config_pin = sha(raw)
    pins = {PYTHON: PYTHON_SHA, str(WRAPPER): value['wrapper_sha256'], str(CONFIG): config_pin,
            str(REVIEW): value['review_sha256'], **BINARY_PINS}
    if service_version:
        pins.update({str(SERVICE_RECORDS/(name+'.json')):pin for name,pin in value['service']['records_sha256'].items()})
    argv = [PYTHON, '-I', '-B', '-S', str(WRAPPER), config_pin]
    return dict(selection=selection, argv=argv, cwd=value['workspace'], environment=dict(CLI_ENV),
        journal_root=str(BASE / 'invocations'), reservation_root=str(BASE / 'reservations'), pinned_files=pins)


def original_registration(raw, record, reservations, prompt, *, terminal_observation=False):
    """Pure cross-check of the original executor intent; no caller status flag.

    The wrapper may see launch_intent before its parent records running. Both
    are the same irreversible original intent, not a new permission or retry.
    """
    config = strict_json(raw)
    args = executor_configuration(raw)
    binding = sha(canonical(dict(argv=args['argv'], cwd=args['cwd'], environment=args['environment'],
        pins=args['pinned_files'], selection=args['selection'], launch_domain=args['reservation_root'])))
    invocation_id = 'inv-' + sha(canonical(dict(operation_id=config['operation_id'], binding=binding)))
    require(type(prompt) is bytes and 0 < len(prompt) <= 65536 and b'\0' not in prompt)
    fields = dict(work_package_id=config['work_package_id'], assignment_id=config['authority']['assignment_id'],
        baseline_sha=config['baseline_sha'], stdin=prompt.decode('utf-8'), stdin_sha256=sha(prompt),
        timeout_seconds=240, max_output_bytes=1048576, model=None)
    require(fields['stdin_sha256'] == config['prompt_sha256'])
    intent = sha(canonical(dict(binding=binding, request=fields, authority=config['authority'])))
    states = ('launch_intent', 'running')
    if terminal_observation:
        states += ('exited', 'stopped', 'timed_out', 'output_limited', 'outcome_unknown')
    require(type(record) is dict and record.get('format') == 'provider-invocation/1'
            and record.get('state') in states
            and record.get('invocation_id') == invocation_id and record.get('binding_sha256') == binding
            and record.get('intent_sha256') == intent and exact(record.get('authority'), config['authority'])
            and exact(record.get('selection'), args['selection'])
            and record.get('work_package_id') == fields['work_package_id']
            and record.get('baseline_sha') == fields['baseline_sha']
            and record.get('stdin_sha256') == fields['stdin_sha256']
            and type(record.get('timeout_seconds')) is int and record['timeout_seconds'] == 240
            and type(record.get('max_output_bytes')) is int and record['max_output_bytes'] == 1048576
            and record.get('pre_spawn_cancellation') is None)
    require(type(reservations) is dict and set(reservations) == {'format', 'intents'}
            and reservations['format'] == 'launch-reservations/1' and type(reservations['intents']) is list)
    rows = [row for row in reservations['intents'] if isinstance(row, dict)
            and (row.get('invocation_id') == invocation_id or row.get('authority', {}).get('workspace_id') == config['authority']['workspace_id'])]
    expected = dict(authority=config['authority'], cwd=config['workspace'], journal_root=args['journal_root'],
        invocation_id=invocation_id, binding_sha256=binding, intent_sha256=intent,
        selection=args['selection'], state='launch_reserved')
    require(len(rows) == 1 and exact(rows[0], expected))
    registered=dict(format='native-cgroup-registration/'+('2' if config['format']=='native-cgroup-launch/2' else '1'), invocation_id=invocation_id,
        binding_sha256=binding, intent_sha256=intent, **{key: config[key] for key in
        ('authority', 'workspace', 'prompt_sha256', 'expires_at', 'parent_identity', 'review_sha256')})
    if config['format']=='native-cgroup-launch/2':registered['service']=config['service']
    return registered


def main(argv=None):
    """Exact prospective outside-repository entry; absent config is disabled.

    No files are installed/created here to grant admission. Only an independently
    reviewed foreground may put the exact original configuration/review and
    protected evidence directory in these slots. Their hashes do not themselves
    prove isolation or authorize provider billing.
    """
    argv = sys.argv if argv is None else argv
    require(len(argv) == 2 and argv[0] == str(WRAPPER) and HASH.fullmatch(argv[1]))
    require(sys.platform == 'linux' and os.getuid() == 1000)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, request_stop)
    raw = read_regular(CONFIG)
    require(sha(raw) == argv[1])
    args = executor_configuration(raw)
    for path, pin in args['pinned_files'].items():
        if path in BINARY_PINS or path == PYTHON:
            continue  # Large exact binaries are verified by the original executor.
        require(sha(read_regular(path)) == pin)
    # Full binary verification repeats the CLI pins just before fork. The
    # pinned Python is this executor's exact argv[0], not a PATH lookup.
    config = strict_json(raw)
    binding = sha(canonical(dict(argv=args['argv'], cwd=args['cwd'], environment=args['environment'],
        pins=args['pinned_files'], selection=args['selection'], launch_domain=args['reservation_root'])))
    inv = 'inv-' + sha(canonical(dict(operation_id=config['operation_id'], binding=binding)))
    record = strict_json(read_regular(Path(args['journal_root']) / (inv + '.json')))
    reservations = strict_json(read_regular(Path(args['reservation_root']) / 'launches.json'))
    require(stat.S_ISREG(os.fstat(0).st_mode) and os.fstat(0).st_size <= 65536)
    prompt = os.pread(0, 65537, 0)
    registered = original_registration(raw, record, reservations, prompt)
    domain = OwnedCgroup(registered, registration_sha256=sha(canonical(registered)),
                        record_root=BASE / 'domain')
    try:
        domain.create()
        domain.spawn_fixed(prompt_sha256=sha(prompt))
        status = domain.monitor()
        # Do not print trusted evidence into provider stdout. ProcessExecutor
        # receives unchanged CLI streams; protected receipts are separate.
        return os.waitstatus_to_exitcode(status) if os.WIFEXITED(status) else 2
    except BaseException:
        # An effect/response failure never re-enters spawn. Only the known
        # original child/domain gets one bounded cleanup attempt. A prior
        # stop intent (including failed cleanup) is not replayed here.
        if domain._fork_owned and not (domain.root / 'stop-intent.json').exists():
            try:
                domain.stop_owned()
            except BaseException:
                pass  # Original intent and any partial receipt stay unknown.
        raise
    finally:
        domain.close()  # On any earlier failure leave original intent unknown.


class NativeCgroupStopController:
    """Fixed original-domain stop integration for ProcessExecutor, not a callback.

    A live wrapper gets SIGTERM and a chance to record its own child wait. If
    that wrapper is lost, a single same-inode cgroup stop is attempted. That
    external observation NEVER invents the missing child wait or clears Store
    unknowns. All waits share one eight-second cleanup deadline.
    """
    def __init__(self, raw):
        self.raw = bytes(raw)
        self.args = executor_configuration(self.raw)
        self.config_pin = sha(self.raw)
        self.root = BASE / 'domain'
        self.binding = sha(canonical(dict(argv=self.args['argv'], cwd=self.args['cwd'],
            environment=self.args['environment'], pins=self.args['pinned_files'],
            selection=self.args['selection'], launch_domain=self.args['reservation_root'])))

    def _registration(self, record):
        require(read_regular(CONFIG) == self.raw and record['binding_sha256'] == self.binding)
        inv = record['invocation_id']
        require(type(inv) is str and re.fullmatch(r'inv-[0-9a-f]{64}', inv))
        reservations = strict_json(read_regular(Path(self.args['reservation_root']) / 'launches.json'))
        prompt = read_regular(Path(self.args['journal_root']) / (inv + '.stdin'))
        return original_registration(self.raw, record, reservations, prompt, terminal_observation=True)

    def _completed(self, registration):
        value = observe_domain(self.root, registration_sha256=sha(canonical(registration)))
        require(exact(value['registration'], registration))
        return value

    def stop(self, record, proc):
        """proc is only the actual ProcessExecutor Popen object, or None on restore."""
        end = time.monotonic() + 8
        registration = self._registration(record)
        result = dict(format='native-cgroup-stop/'+str(version(registration)), invocation_id=registration['invocation_id'],
            registration_sha256=sha(canonical(registration)), state='unknown',
            evidence_sha256=None, child_wait_observed=False, wrapper_wait_observed=False,
            original_domain_empty=False, original_domain_removed=False,
            writer_stop_confirmed=False, execution_admitted=False)
        try:
            observed = self._completed(registration)
        except (OSError, ValueError, KeyError, TypeError):
            observed = None
        if observed is not None:
            result.update(state='domain_observed', evidence_sha256=observed['evidence_sha256'],
                          child_wait_observed=True, original_domain_empty=True, original_domain_removed=True)
            if proc is not None:
                proc.wait(timeout=max(0, end - time.monotonic()))
                result['wrapper_wait_observed'] = True
            return result
        intent = self.root / 'external-stop-intent.json'
        if intent.exists() or intent.is_symlink():
            # A lost response does not grant another signal/cleanup attempt.
            # Existing unknown remains evidence for explicit later review.
            return result
        save_new(self.root, intent.name, dict(format='native-cgroup-external-stop/'+str(version(registration)),
            registration=registration, registration_sha256=result['registration_sha256']))
        errors = []
        domain = None
        try:
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=min(2, max(0, end - time.monotonic())))
                    result['wrapper_wait_observed'] = True
                except subprocess.TimeoutExpired:
                    pass
            elif proc is not None:
                proc.wait(timeout=max(0, end - time.monotonic()))
                result['wrapper_wait_observed'] = True
            try:
                observed = self._completed(registration)
            except (OSError, ValueError, KeyError, TypeError):
                observed = None
            if observed is not None:
                result.update(state='domain_observed', evidence_sha256=observed['evidence_sha256'],
                    child_wait_observed=True, original_domain_empty=True, original_domain_removed=True)
            else:
                # Original records, not name-only adoption. Missing creation
                # receipt/inode is unknown; do not touch any discovered group.
                original = strict_json(read_regular(self.root / 'domain-intent.json'))
                expected = dict(format='native-cgroup-intent/'+str(version(registration)), registration=registration,
                    registration_sha256=result['registration_sha256'], name=validate_registration(registration))
                require(exact(original, expected))
                created = strict_json(read_regular(self.root / 'domain-created.json'))
                require(set(created) == {'identity', 'name'} and created['name'] == expected['name'])
                domain = OwnedCgroup(registration, registration_sha256=result['registration_sha256'], record_root=self.root)
                domain._platform()
                domain.fd = os.open(domain.path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
                domain.domain_identity = created['identity']
                domain._same()
                require(time.monotonic() < end)
                # The external-stop intent is durable BEFORE this effect.
                domain._write('cgroup.kill', b'1\n')
                raw = b''
                while time.monotonic() < end:
                    raw = domain._read('cgroup.events')
                    if events(raw)[b'populated'] == b'0':
                        result['original_domain_empty'] = True
                        break
                    time.sleep(min(.025, max(0, end - time.monotonic())))
                require(result['original_domain_empty'])
                save_new(self.root, 'external-empty-observed.json', dict(identity=domain.domain_identity,
                    events=raw.decode('ascii'), child_wait_observed=False))
                domain._same()
                require(domain._read('cgroup.procs') == b'' and time.monotonic() < end)
                save_new(self.root, 'external-remove-intent.json', dict(identity=domain.domain_identity, name=domain.name))
                os.rmdir(domain.path)
                try:
                    domain.path.lstat()
                except FileNotFoundError:
                    result['original_domain_removed'] = True
                else:
                    raise ValueError('same-domain absence unknown')
                # Keep state unknown and child_wait_observed false. A kernel
                # empty observation is not the lost parent's wait receipt.
        except Exception as error:
            errors.append(type(error).__name__)
        finally:
            if domain is not None:
                try:
                    domain.close()
                except Exception as error:
                    errors.append(type(error).__name__)
            # Stop only this actual wrapper handle. This never stands in for a
            # descendant/domain stop and does not grant another cleanup budget.
            if proc is not None:
                try:
                    if proc.poll() is None:
                        proc.kill()
                    remaining = end - time.monotonic()
                    if remaining > 0:
                        proc.wait(timeout=remaining)
                        result['wrapper_wait_observed'] = True
                except Exception as error:
                    errors.append(type(error).__name__)
        result['cleanup_errors'] = errors
        save_new(self.root, 'external-stop-result.json', result)
        return result


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception:
        # No paths/config/proposal/credentials in stdout or exception strings.
        raise SystemExit(2)
