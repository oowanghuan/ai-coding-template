"""Fixed, standalone stdlib Linux document recorder; SOURCE, not installed.

Only an independently reviewed copy at BASE/recorder.py may execute. A digest
argument selects existing trusted input bytes, never grants Owner authority.
The caller must reconcile original authorization/budget outside this tool.
No framework import, provider, arbitrary root/command, or execution callback.
"""
from datetime import datetime, timezone
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import pwd
import re
import selectors
import signal
import stat
import subprocess
import sys
import tarfile
import time
import uuid

BASE = Path(pwd.getpwuid(os.getuid()).pw_dir) / '.codex/v4-project-lead/wp303-evidence/linux-quality-recorder-20261207'
T = BASE / 'T'
DOCKER = '/usr/local/bin/docker'
DOCKER_TARGET = Path('/Applications/Docker.app/Contents/Resources/bin/docker')
DOCKER_SHA = 'd47e67dc2187c8e9ea2bf9cb83f1fd4b7cfce95a34acaf9c31b6c38328b1efc9'
BASE_IMAGE = 'c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4'
CHECKER_SHA = 'c9dd429f7089fed87917bf8a82c60a552b05db2029b2711e398676fa9231bfe0'
PLACEHOLDER = b'linux-quality-write-denial-placeholder/1\n'
SUBJECT = {'artifact.txt', 'check.py', 'delivery-binding.json'}
HASH = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z')
ZERO_TIME = '0001-01-01T00:00:00Z'
STOP = [False]


def require(value):
    if not value: raise ValueError('fixed recorder input or observation rejected')


def digest(raw): return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()


def parse(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result); result[k] = v
        return result
    def bad(_): raise ValueError('nonfinite input')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)


def fields(value, names): require(type(value) is dict and set(value) == set(names.split()))
def hash_value(value): require(type(value) is str and HASH.fullmatch(value) is not None); return value


def read(path, maximum=2 * 1024 * 1024):
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path and not any(p.is_symlink() for p in (path, *path.parents)))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= maximum)
        with os.fdopen(os.dup(fd), 'rb') as stream: raw = stream.read(maximum + 1)
        after = os.fstat(fd)
        require(len(raw) <= maximum and (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns) ==
                (after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns))
        return raw
    finally: os.close(fd)


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)


def mkdir(path):
    require(not path.is_symlink() and path.parent.resolve() == path.parent)
    path.mkdir(mode=0o700); sync_dir(path.parent)


def write_new(path, raw):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), 'wb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    sync_dir(path.parent)


def save(path, value):
    pending = path.with_name(path.name + '.pending')
    write_new(pending, canonical(value) + b'\n')
    os.replace(pending, path); sync_dir(path.parent)


def utc(): return datetime.now(timezone.utc).isoformat()


def stamp(value):
    require(type(value) is str and len(value) <= 80)
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(parsed.tzinfo is not None and parsed.utcoffset().total_seconds() == 0)
    return parsed.timestamp()


def window(registration, previous=None):
    created, expires = stamp(registration['created_at']), stamp(registration['expires_at'])
    now = time.time()
    require(created <= now < expires and 0 < expires - created <= 900)
    if previous is not None:
        require(created >= stamp(previous['created_at']) and expires <= stamp(previous['expires_at']))
    return expires


def pinned(path, pin):
    raw = read(path); require(digest(raw) == hash_value(pin)); return raw


def environment():
    return dict(HOME=str(BASE / 'cli-home'), PATH='/usr/bin:/bin:/usr/sbin:/sbin', LANG='C')


def dependencies():
    require(Path(__file__).resolve() == BASE / 'recorder.py')
    require(Path(DOCKER).is_symlink() and os.readlink(DOCKER) == str(DOCKER_TARGET))
    require(digest(read(DOCKER_TARGET, 100 * 1024 * 1024)) == DOCKER_SHA)
    sock = Path(pwd.getpwuid(os.getuid()).pw_dir) / '.docker/run/docker.sock'
    info = sock.stat(); require(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid())
    for path in (BASE, T):
        require(path.resolve() == path and path.is_dir() and not path.is_symlink())
    for name in ('cli-home', 'docker-config'):
        path = BASE / name
        if not path.exists(): mkdir(path)
        require(path.resolve() == path and path.is_dir() and not path.is_symlink())
    config = BASE / 'docker-config/config.json'
    if not config.exists(): write_new(config, b'{}\n')
    require(read(config, 16) == b'{}\n' and set(p.name for p in config.parent.iterdir()) == {'config.json'}
            and not list((BASE / 'cli-home').iterdir()))


def docker_argv(args):
    socket = Path(pwd.getpwuid(os.getuid()).pw_dir) / '.docker/run/docker.sock'
    return [DOCKER, '--host', 'unix://' + str(socket), '--config', str(BASE / 'docker-config'), *args]


def _capture(argv, data, timeout, maximum, cleanup, absolute):
    """Fixed CLI pipe transport; tests replace this boundary, never tool journaling."""
    deadline = time.monotonic() + timeout
    if absolute is not None:
        deadline = min(deadline, time.monotonic() + max(0, absolute - time.time()))
    proc = None; buffers = {'stdout': bytearray(), 'stderr': bytearray()}; eof = {'stdout': False, 'stderr': False}
    error = None; code = None; offset = 0
    try:
        require(time.monotonic() < deadline and (cleanup or not STOP[0]))
        proc = subprocess.Popen(argv, env=environment(), stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True, start_new_session=True)
        with selectors.DefaultSelector() as selector:
            for name in buffers:
                stream = getattr(proc, name); os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ, name)
            if data:
                os.set_blocking(proc.stdin.fileno(), False); selector.register(proc.stdin, selectors.EVENT_WRITE, 'stdin')
            else: proc.stdin.close()
            while selector.get_map():
                if time.monotonic() >= deadline or (absolute is not None and time.time() >= absolute) or (STOP[0] and not cleanup):
                    raise TimeoutError('fixed phase deadline or stop')
                for key, _ in selector.select(.05):
                    if key.data == 'stdin':
                        offset += os.write(key.fd, data[offset:offset + 65536])
                        if offset == len(data): selector.unregister(key.fileobj); key.fileobj.close()
                    else:
                        chunk = os.read(key.fd, 65536)
                        if not chunk:
                            eof[key.data] = True; selector.unregister(key.fileobj); key.fileobj.close(); continue
                        limit = maximum if key.data == 'stdout' else 1024 * 1024
                        remaining = limit - len(buffers[key.data]); buffers[key.data].extend(chunk[:remaining])
                        if len(chunk) > remaining: raise ValueError('output truncated at fixed limit')
            code = proc.wait(timeout=max(.001, deadline - time.monotonic()))
            require(time.monotonic() < deadline and (absolute is None or time.time() < absolute)
                    and (cleanup or not STOP[0]) and all(eof.values()))
    except BaseException as caught:
        error = type(caught).__name__
    finally:
        if proc is not None:
            try:
                if proc.poll() is None:
                    try: os.killpg(proc.pid, signal.SIGTERM)
                    except ProcessLookupError: pass
                    try: proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL); proc.wait(timeout=2)
                if code is None: code = proc.poll()
            except BaseException as caught: error = error or type(caught).__name__
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                try: stream.close()
                except BaseException as caught: error = error or type(caught).__name__
    return bytes(buffers['stdout']), bytes(buffers['stderr']), code, eof, error


def tool(op, journal, logroot, label, args, *, data=b'', timeout=30, maximum=4 * 1024 * 1024,
         allowed=(0,), cleanup=False, absolute=None):
    """Persist the original intent before a CLI effect; keep raw capture on failure.

    One deadline covers pipe I/O AND child exit. Killing this owned CLI never
    proves daemon rollback. Unknown steps remain unknown after stop/cleanup.
    """
    if not cleanup:
        require(not STOP[0] and time.time() < stamp(op['expires_at']))
        expiry = stamp(op['expires_at'])
        absolute = expiry if absolute is None else min(expiry, absolute)
    index = len(op['steps']); require(index < 100)
    prefix = '%02d' % index
    row = dict(index=index, label=label, argv=docker_argv(args), input_sha256=digest(data), state='intent')
    op['steps'].append(row); op['pending_effect'] = label; save(journal, op)
    out, err, code, eof, error = _capture(row['argv'], data, timeout, maximum, cleanup, absolute)
    if error is None and (code not in allowed or not all(eof.values()) or
            (not cleanup and (STOP[0] or time.time() >= absolute))):
        error = 'UnverifiedCompletion'
    for name, raw in [('stdout',out),('stderr',err)]: write_new(logroot/(prefix+'.'+name),raw)
    row.update(state='unknown' if error else 'returned', exit_code=code,
        stdout_sha256=digest(out), stderr_sha256=digest(err), stdout_size=len(out), stderr_size=len(err),
        stdout_eof=eof['stdout'], stderr_eof=eof['stderr'], error_type=error)
    if error: op['state']='unknown'
    elif op['state']!='unknown': op['pending_effect']=None
    save(journal,op)
    if error: raise ValueError('original CLI effect or capture unknown')
    return out,err,code


def container_absent(code, stdout, stderr, cid):
    """Recognize only original-ID inspect absence; preserve both raw dialects."""
    return (type(code) is int and code == 1 and type(stdout) is bytes and stdout == b'[]\n'
        and type(stderr) is bytes and type(cid) is str and re.fullmatch('[0-9a-f]{64}', cid) is not None
        and stderr in (('error: no such object: ' + cid + '\n').encode('ascii'),
                       ('Error: No such object: ' + cid + '\n').encode('ascii')))


def inspect(op, journal, logs, identity, *, image=False, label='inspect', cleanup=False):
    raw, _, _ = tool(op, journal, logs, label, (['image', 'inspect'] if image else ['inspect']) + [identity], cleanup=cleanup)
    value = parse(raw); require(type(value) is list and len(value) == 1 and type(value[0]) is dict)
    return value[0], raw


def payload(capsule):
    return dict(format='linux-document-image-payload/1',subject_manifest_sha256=capsule['capsule']['subject']['manifest_sha256'],
        placeholder=dict(path='/T/plan.json',role='write-denial-placeholder',sha256=digest(PLACEHOLDER)))


def subject_inputs(config):
    capsule_raw = pinned(T / 'capsule.json', config['capsule_sha256']); capsule = parse(capsule_raw)
    fields(capsule, 'format profile capsule'); require(capsule['format'] == 'linux-document-capsule/1'
        and capsule['profile'] == 'linux-fixed-document-checker/1')
    core = capsule['capsule']; fields(core, 'subject manifest commit_object entrypoint')
    require(core['entrypoint'] == 'check.py' and type(core['manifest']) is dict and set(core['manifest']) == SUBJECT)
    require(set(p.name for p in (T / 'subject').iterdir()) == SUBJECT)
    files = {}
    for name in sorted(SUBJECT):
        fields(core['manifest'][name], 'sha256 mode')
        raw = read(T / 'subject' / name, 65536)
        require(core['manifest'][name] == dict(sha256=digest(raw), mode='100644')); files[name] = raw
    require(digest(files['check.py']) == CHECKER_SHA and digest(files['delivery-binding.json']) == config['binding_sha256'])
    binding = parse(files['delivery-binding.json'])
    require(binding['artifact_sha256'] == digest(files['artifact.txt']) and binding['provenance'] == 'synthetic_fixture'
            and binding['scope'] == 'document-artifact')
    require(core['subject']['manifest_sha256'] == digest(canonical(core['manifest'])))
    oracle = parse(pinned(T / 'oracle.json', config['oracle_sha256']))
    fields(oracle, 'format wp_id wp_revision criteria_ref tests')
    require(oracle['format'] == 'document-acceptance-oracle/1' and oracle['wp_id'] == binding['wp_id']
            and oracle['wp_revision'] == binding['wp_revision'] and len(oracle['tests']) == 1)
    case = oracle['tests'][0]; fields(case, 'id required input expected_exit expected_stdout_sha256 timeout_seconds skip_reason')
    require(case['id'] == config['case_id'] and ID.fullmatch(case['id']) and case['required'] is True
            and case['input'] == '' and type(case['expected_exit']) is int and case['expected_exit'] == 0
            and case['skip_reason'] is None and type(case['timeout_seconds']) is int and 1 <= case['timeout_seconds'] <= 30)
    hash_value(case['expected_stdout_sha256'])
    return capsule, files, oracle


def tar_payload(files):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w', format=tarfile.USTAR_FORMAT) as archive:
        for name in ('T', 'T/subject', 'C'):
            info = tarfile.TarInfo(name); info.type = tarfile.DIRTYPE; info.mode = 0o755; archive.addfile(info)
        for name, raw in sorted(dict({'T/plan.json': PLACEHOLDER}, **{'T/subject/' + n: b for n, b in files.items()}).items()):
            info = tarfile.TarInfo(name); info.mode = 0o444; info.size = len(raw); archive.addfile(info, io.BytesIO(raw))
    return buffer.getvalue()


def archive_file(raw, expected, maximum):
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:') as archive:
        members = archive.getmembers(); require(len(members) == 1)
        member = members[0]; require(member.name == expected and member.isreg() and not member.linkname
            and 0 <= member.size <= maximum)
        with archive.extractfile(member) as stream: data = stream.read(maximum + 1)
        require(len(data) == member.size)
        return data


def seed_check(value, op, name):
    require(value['Id'] == op['seed_id'] and value['Name'] == '/' + name and value['Image'] == 'sha256:' + BASE_IMAGE
        and value['State']['Status'] == 'created' and value['State']['Running'] is False and value['State']['Pid'] == 0
        and value['State']['StartedAt'] == ZERO_TIME and not value['Mounts']
        and value['Config']['Labels'].get('v4.operation') == op['operation_id']
        and value['Config']['Labels'].get('v4.nonce') == op['nonce']
        and value['Config']['Labels'].get('v4.payload') == op['image_payload_sha256']
        and value['HostConfig']['NetworkMode'] == 'none' and not value['HostConfig']['Privileged']
        and not value['HostConfig'].get('Binds') and not value['HostConfig'].get('VolumesFrom'))


def preparation_input(pin):
    raw = pinned(T / 'preparation.json', pin); config = parse(raw)
    fields(config, 'format run_id case_id base_image_sha256 capsule_sha256 binding_sha256 oracle_sha256 '
        'controller_sha256 recorder_sha256 prepare_review_sha256 runtime_sha256 created_at expires_at')
    require(config['format'] == 'linux-document-recorder-preparation/1' and config['base_image_sha256'] == BASE_IMAGE)
    for key in ('run_id', 'case_id'): require(type(config[key]) is str and ID.fullmatch(config[key]))
    for key in config:
        if key.endswith('_sha256'): hash_value(config[key])
    window(config)
    require(digest(read(BASE / 'recorder.py', 1024 * 1024)) == config['recorder_sha256'])
    pinned(T / 'controller.py', config['controller_sha256'])
    pinned(T / 'prepare-review.json', config['prepare_review_sha256'])
    runtime = parse(pinned(T / 'runtime-input.json', config['runtime_sha256']))
    fields(runtime, 'format base_image_sha256 python_sha256 python_version')
    require(runtime['format'] == 'linux-document-base-runtime/1' and runtime['base_image_sha256'] == BASE_IMAGE
        and type(runtime['python_version']) is str and 0 < len(runtime['python_version']) <= 100)
    hash_value(runtime['python_sha256'])
    return raw, config, runtime


def prepare(pin):
    raw, config, runtime = preparation_input(pin)
    capsule, files, _ = subject_inputs(config); image_payload = payload(capsule)
    directory = T / 'preparation'; mkdir(directory)  # Any prior attempt blocks a new prepare.
    for name, data in [('prepare-registration.json', raw),
        ('prepare-review.json', pinned(T / 'prepare-review.json', config['prepare_review_sha256'])),
        ('runtime-input.json', pinned(T / 'runtime-input.json', config['runtime_sha256']))]: write_new(directory / name, data)
    journal = directory / 'operation.json'
    op = dict(format='linux-document-recorder-operation/1',phase='prepare',operation_id=config['run_id'] + ':image',
        run_id=config['run_id'],case_id=config['case_id'],registration_sha256=pin,recorder_sha256=config['recorder_sha256'],
        controller_sha256=config['controller_sha256'],nonce=uuid.uuid4().hex,state='preparing',pending_effect=None,
        base_image_sha256=BASE_IMAGE,image_payload_sha256=digest(canonical(image_payload)),seed_id=None,image_sha256=None,
        python_sha256=runtime['python_sha256'],python_version=runtime['python_version'],
        created_at=utc(),expires_at=config['expires_at'],steps=[])
    save(journal, op)
    seed_name = 'v4-linux-document-input-' + pin[:24]
    try:
        base, base_raw = inspect(op,journal,directory,'sha256:' + BASE_IMAGE,image=True,label='base-image')
        require(base['Id'] == 'sha256:' + BASE_IMAGE and base['Os'] == 'linux' and base['Architecture'] == 'arm64'
                and not base['Config'].get('Volumes') and not base['Config'].get('Healthcheck'))
        write_new(directory / 'base-image.json', base_raw)
        raw, _, _ = tool(op,journal,directory,'create-seed',['create','--name',seed_name,'--pull=never','--network=none',
            '--cap-drop=ALL','--security-opt=no-new-privileges:true','--label','v4.operation=' + op['operation_id'],
            '--label','v4.nonce=' + op['nonce'],'--label','v4.payload=' + op['image_payload_sha256'],'sha256:' + BASE_IMAGE])
        op['seed_id'] = hash_value(raw.decode().strip()); save(journal,op)
        initial, _ = inspect(op,journal,directory,op['seed_id'],label='seed-created'); seed_check(initial,op,seed_name)
        binary_tar, _, _ = tool(op,journal,directory,'base-python-bytes',['cp',op['seed_id'] + ':/usr/bin/python3.12','-'],maximum=32*1024*1024)
        binary = archive_file(binary_tar,'python3.12',24*1024*1024)
        require(digest(binary) == runtime['python_sha256'])
        write_new(directory / 'python-observation.json',canonical(dict(format='linux-document-python-observation/1',
            base_image_sha256=BASE_IMAGE,path='/usr/bin/python3.12',archive_record='03.stdout',
            archive_sha256=digest(binary_tar),member_sha256=digest(binary),size=len(binary))))
        tool(op,journal,directory,'copy-fixed-payload',['cp','-a','-',op['seed_id'] + ':/'],data=tar_payload(files))
        expected = {'/T','/T/subject','/T/plan.json','/C'} | {'/T/subject/' + n for n in SUBJECT}
        diff, _, _ = tool(op,journal,directory,'seed-diff',['diff',op['seed_id']])
        rows = diff.decode().splitlines(); require(rows and set(rows) == {'A ' + n for n in expected})
        for name, original in dict({'/T/plan.json':PLACEHOLDER}, **{'/T/subject/' + n:b for n,b in files.items()}).items():
            copied, _, _ = tool(op,journal,directory,'verify-image-payload',['cp',op['seed_id'] + ':' + name,'-'],maximum=131072)
            require(archive_file(copied,Path(name).name,65536) == original)
        before, _ = inspect(op,journal,directory,op['seed_id'],label='seed-before-commit'); seed_check(before,op,seed_name)
        result, _, _ = tool(op,journal,directory,'commit-fixed-image',['commit',op['seed_id']])
        identity = result.decode().strip(); require(re.fullmatch('sha256:[0-9a-f]{64}',identity))
        op['image_sha256'] = identity[7:]; save(journal,op)
        after, _ = inspect(op,journal,directory,op['seed_id'],label='seed-after-commit'); seed_check(after,op,seed_name)
        image, image_raw = inspect(op,journal,directory,identity,image=True,label='derived-image')
        require(image['Id'] == identity and image['Os'] == 'linux' and image['Architecture'] == 'arm64'
            and image['RootFS']['Layers'][:-1] == base['RootFS']['Layers']
            and len(image['RootFS']['Layers']) == len(base['RootFS']['Layers']) + 1)
        expected_config = dict(base['Config']); expected_config['Labels'] = dict(expected_config.get('Labels') or {},
            **{'v4.operation':op['operation_id'],'v4.nonce':op['nonce'],'v4.payload':op['image_payload_sha256'],
               'desktop.docker.io/ports.scheme':'v2'})
        normalize = lambda v:{k:x for k,x in v.items() if x not in (None,'',[],{})}
        require(normalize(image['Config']) == normalize(expected_config))
        write_new(directory / 'derived-image.json', image_raw)
        require(subject_inputs(config)[1] == files); window(config)
        op['state'] = 'complete'; op['pending_effect'] = None; save(journal,op)
        hashes = {p.name:digest(read(p,32*1024*1024)) for p in sorted(directory.iterdir())}
        manifest = dict(format='linux-document-preparation/1',operation_id=op['operation_id'],
            base_image_sha256=BASE_IMAGE,image_sha256=op['image_sha256'],image_payload_sha256=op['image_payload_sha256'],records=hashes)
        write_new(directory / 'manifest.json',canonical(manifest))
        return manifest
    except BaseException:
        op['state'] = 'unknown'
        try: save(journal,op)
        except BaseException: pass
        raise  # Never recreate a seed/commit, delete evidence, or renew this input.


def prepared(pin):
    directory = T / 'preparation'; raw = pinned(directory / 'manifest.json', pin); manifest = parse(raw)
    fields(manifest,'format operation_id base_image_sha256 image_sha256 image_payload_sha256 records')
    require(manifest['format'] == 'linux-document-preparation/1' and manifest['base_image_sha256'] == BASE_IMAGE)
    mandatory={'operation.json','base-image.json','derived-image.json','prepare-review.json',
        'prepare-registration.json','runtime-input.json','python-observation.json'}
    rawlogs={'%02d.%s'%(i,c) for i in range(14) for c in ('stdout','stderr')}
    require(type(manifest['records']) is dict and set(manifest['records']) == mandatory | rawlogs
        and set(p.name for p in directory.iterdir()) == set(manifest['records']) | {'manifest.json'})
    for name, expected in manifest['records'].items():
        require(re.fullmatch(r'(operation|base-image|derived-image|prepare-review|prepare-registration|runtime-input|python-observation)\.json|[0-9]{2}\.(stdout|stderr)',name))
        require(digest(read(directory/name,32*1024*1024)) == hash_value(expected))
    op = parse(read(directory/'operation.json')); registration = parse(read(directory/'prepare-registration.json'))
    require(op['phase'] == 'prepare' and op['state'] == 'complete' and op['pending_effect'] is None
        and op['registration_sha256'] == digest(read(directory/'prepare-registration.json'))
        and op['operation_id'] == registration['run_id'] + ':image' == manifest['operation_id']
        and op['image_sha256'] == manifest['image_sha256'] and op['base_image_sha256'] == BASE_IMAGE
        and op['image_payload_sha256'] == manifest['image_payload_sha256'])
    labels=['base-image','create-seed','seed-created','base-python-bytes','copy-fixed-payload','seed-diff',
        *(['verify-image-payload']*4),'seed-before-commit','commit-fixed-image','seed-after-commit','derived-image']
    require(type(op['steps']) is list and len(op['steps'])==14
        and [row['label'] for row in op['steps']]==labels
        and [row['index'] for row in op['steps']]==list(range(14)))
    for row in op['steps']:
        for channel in ('stdout','stderr'):
            raw=read(directory/('%02d.%s'%(row['index'],channel)),32*1024*1024 if row['index']==3 else 4*1024*1024)
            require(row[channel+'_sha256']==digest(raw) and row[channel+'_size']==len(raw))
    require(all(row['state'] == 'returned' and row['exit_code'] == 0 and row['stdout_eof'] is True
        and row['stderr_eof'] is True and row['error_type'] is None for row in op['steps']))
    return manifest, op, registration


def final_input(pin):
    raw = pinned(T / 'final-registration.json', pin); reg = parse(raw)
    fields(reg,'format run_id case_id prepare_manifest_sha256 plan_sha256 domain_sha256 oracle_sha256 '
        'review_sha256 controller_sha256 recorder_sha256 trust_sha256 created_at expires_at')
    require(reg['format'] == 'linux-document-recorder-registration/1')
    for key in reg:
        if key.endswith('_sha256'): hash_value(reg[key])
    manifest, original, prep = prepared(reg['prepare_manifest_sha256'])
    window(reg,prep)
    require(all(reg[k] == prep[k] for k in ('run_id','case_id','oracle_sha256','controller_sha256','recorder_sha256')))
    require(digest(read(BASE/'recorder.py',1024*1024)) == reg['recorder_sha256'])
    pinned(T/'controller.py',reg['controller_sha256']); pinned(T/'recorder.py',reg['recorder_sha256'])
    plan = parse(pinned(T/'plan.json',reg['plan_sha256'])); domain = parse(pinned(T/'domain.json',reg['domain_sha256']))
    pinned(T/'review.json',reg['review_sha256']); oracle=parse(pinned(T/'oracle.json',reg['oracle_sha256']))
    trust = parse(pinned(T/'trust.json',reg['trust_sha256']))
    require(trust['format']=='quality-trust/1' and set(trust['runs'])=={reg['run_id']})
    registration=trust['runs'][reg['run_id']]
    require(registration == dict(root=str(T),plan_sha256=reg['plan_sha256'],collector_sha256=plan['collector_sha256'],
        wp_id=plan['wp_id'],wp_revision=plan['wp_revision'],subject=plan['subject']))
    require(plan['format']=='linux-document-quality-plan/2' and plan['run_id']==reg['run_id']
        and plan['kind']=='document' and plan['trusted_root']==str(T) and plan['subject_root']==str(T/'subject')
        and plan['scratch_root']==str(BASE/'C') and plan['entrypoint']=='check.py'
        and plan['tests']==oracle['tests'] and len(plan['tests'])==1 and plan['tests'][0]['id']==reg['case_id'])
    capsule,files,_=subject_inputs(prep)
    require(all(plan[k]==capsule['capsule'][k] for k in ('subject','manifest','commit_object','entrypoint')))
    require(domain['format']=='linux-document-domain/2' and domain['profile']=='linux-fixed-document-checker/1'
        and domain['image_sha256']==manifest['image_sha256'] and domain['base_image_sha256']==BASE_IMAGE
        and domain['image_payload']==payload(capsule) and domain['prepare_manifest_sha256']==reg['prepare_manifest_sha256']
        and domain['python_sha256']==original['python_sha256'] and domain['python_version']==original['python_version']
        and domain['controller_sha256']==reg['controller_sha256'] and domain['recorder_sha256']==reg['recorder_sha256']
        and domain['review_sha256']==reg['review_sha256'] and domain['container_subject_root']=='/T/subject'
        and domain['container_plan']=='/T/plan.json' and domain['container_scratch_root']=='/C')
    require(plan['environment']==dict(platform='linux',python='/usr/bin/python3',python_version=domain['python_version'],
        sandbox='linux-fixed-document-container/2'))
    for key in ('domain_sha256','recorder_sha256','controller_sha256','review_sha256','oracle_sha256'):
        require(plan['linux_document'][key]==reg[key])
    require(plan['linux_document']['record_root']==str(T/'records'))
    return raw,reg,prep,plan,domain


def case_environment(case_id):
    return dict(PATH='/usr/bin:/bin',HOME='/C/'+case_id,TMPDIR='/C/'+case_id,LANG='C.UTF-8',LC_ALL='C.UTF-8',
        HOSTNAME='v4-quality-case',PLAYWRIGHT_BROWSERS_PATH='/ms-playwright',PYTHONUNBUFFERED='1',
        PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')


def case_args(name,reg,domain,nonce):
    case_id=reg['case_id']; args=['create','-i','--name',name,'--pull=never','--network=none','--read-only',
        '--user','65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges:true','--pids-limit=32',
        '--memory=256m','--memory-swap=256m','--cpus=1','--shm-size=16m','--log-driver=none',
        '--tmpfs','/C/'+case_id+':rw,noexec,nosuid,nodev,size=16m,mode=700,uid=65534,gid=65534',
        '--hostname','v4-quality-case','--workdir','/C/'+case_id,'--entrypoint','/usr/bin/python3',
        '--label','v4.run='+reg['run_id'],'--label','v4.case='+case_id,'--label','v4.plan='+reg['plan_sha256'],
        '--label','v4.recorder='+reg['recorder_sha256'],'--label','v4.nonce='+nonce]
    for k,v in case_environment(case_id).items(): args+=['--env',k+'='+v]
    return args+['sha256:'+domain['image_sha256'],'-I','-B','-S','/T/subject/check.py']


def owned_case(value,reg,domain,cid,name,nonce):
    c=value['Config'];h=value['HostConfig']
    require(value['Id']==cid and value['Name']=='/'+name and value['Image']=='sha256:'+domain['image_sha256']
        and value['Mounts']==[] and c['Labels'].get('v4.nonce')==nonce
        and all(c['Labels'].get(k)==v for k,v in {'v4.run':reg['run_id'],'v4.case':reg['case_id'],
            'v4.plan':reg['plan_sha256'],'v4.recorder':reg['recorder_sha256']}.items())
        and c['User']=='65534:65534' and c['Hostname']=='v4-quality-case' and c['Entrypoint']==['/usr/bin/python3']
        and c['Cmd']==['-I','-B','-S','/T/subject/check.py'] and c['WorkingDir']=='/C/'+reg['case_id']
        and c['OpenStdin'] is True and c['Tty'] is False and not c.get('Volumes')
        and sorted(c['Env'])==sorted(k+'='+v for k,v in case_environment(reg['case_id']).items())
        and h['NetworkMode']=='none' and h['ReadonlyRootfs'] is True and h['Privileged'] is False
        and h['PidMode']=='' and h['IpcMode']=='private' and not h['CapAdd'] and h['CapDrop']==['ALL']
        and h['SecurityOpt']==['no-new-privileges:true'] and h['PidsLimit']==32 and h['Memory']==268435456
        and h['MemorySwap']==268435456 and h['NanoCpus']==1000000000 and h['ShmSize']==16777216
        and all(not h.get(k) for k in ('PortBindings','Binds','VolumesFrom','Devices','DeviceRequests'))
        and h['Tmpfs']=={'/C/'+reg['case_id']:'rw,noexec,nosuid,nodev,size=16m,mode=700,uid=65534,gid=65534'}
        and h['LogConfig']=={'Type':'none','Config':{}} and h['RestartPolicy']=={'Name':'no','MaximumRetryCount':0})


def record(pin):
    raw,reg,prep,plan,domain=final_input(pin)
    journal=T/'record-operation.json'; require(not journal.exists() and not journal.with_name(journal.name+'.pending').exists())
    require(not (T/'records').exists() and not (T/'record-registration.json').exists())
    write_new(T/'record-registration.json',raw)
    op=dict(format='linux-document-recorder-operation/1',phase='record',operation_id=reg['run_id']+':'+reg['case_id'],
        run_id=reg['run_id'],case_id=reg['case_id'],registration_sha256=pin,nonce=uuid.uuid4().hex,
        state='recording',pending_effect=None,created_at=utc(),expires_at=reg['expires_at'],cid=None,steps=[])
    save(journal,op); logs=T/'record-logs';mkdir(logs);records=T/'records';mkdir(records)
    runtime=dict(format='linux-quality-runtime/2',image_sha256=domain['image_sha256'],python_sha256=domain['python_sha256'],
        python_version=domain['python_version'],controller_sha256=reg['controller_sha256'],recorder_sha256=reg['recorder_sha256'],
        base_image_sha256=BASE_IMAGE,image_payload_sha256=digest(canonical(domain['image_payload'])),
        prepare_manifest_sha256=reg['prepare_manifest_sha256'],registration_sha256=pin,
        python_version_source='external-runtime-input',python_sha256_source='never-started-image-file',
        runtime_input_sha256=digest(read(T/'preparation/runtime-input.json')),
        python_observation_sha256=digest(read(T/'preparation/python-observation.json')))
    write_new(records/'runtime.json',canonical(runtime))
    write_new(records/'run-intent.json',canonical(dict(format='linux-quality-run-intent/2',run_id=reg['run_id'],
        plan_sha256=reg['plan_sha256'],domain_sha256=reg['domain_sha256'],controller_sha256=reg['controller_sha256'],
        recorder_sha256=reg['recorder_sha256'],runtime_sha256=digest(canonical(runtime)),created_at=utc())))
    case=plan['tests'][0];case_root=records/case['id'];mkdir(case_root)
    name='v4-quality-'+digest((reg['plan_sha256']+':'+case['id']).encode())[:32]
    intent=dict(format='linux-quality-case-intent/2',run_id=reg['run_id'],case_id=case['id'],operation_id=op['operation_id'],
        plan_sha256=reg['plan_sha256'],domain_sha256=reg['domain_sha256'],recorder_sha256=reg['recorder_sha256'],
        container_name=name,command=['/usr/bin/python3','-I','-B','-S','/T/subject/check.py'],cwd='/C/'+case['id'],
        input_sha256=digest(b''),created_at=utc())
    write_new(case_root/'intent.json',canonical(intent))
    cid=None; created=None; original_error=None
    try:
        out,_,_=tool(op,journal,logs,'create-case',case_args(name,reg,domain,op['nonce']))
        cid=hash_value(out.decode().strip());op['cid']=cid;save(journal,op)
        created,created_raw=inspect(op,journal,logs,cid,label='created-case')
        owned_case(created,reg,domain,cid,name,op['nonce'])
        state=created['State'];require(state['Status']=='created' and state['Running'] is False and state['Pid']==0
            and state['StartedAt']==ZERO_TIME and not state['Dead'] and not state['Restarting'] and not state['OOMKilled'])
        require(stamp(intent['created_at'])<=stamp(created['Created']))
        write_new(case_root/'created.json',created_raw)
        # Reconcile the SAME external registration immediately before the only start.
        require(pinned(T/'final-registration.json',pin)==raw);remaining=window(reg,prep)
        require(final_input(pin)[1]==reg and not STOP[0])
        stdout,stderr,exit_code=tool(op,journal,logs,'start-case',['start','-ai',cid],timeout=case['timeout_seconds'],
            maximum=1024*1024,allowed=tuple(range(256)),absolute=remaining)
        stopped,stopped_raw=inspect(op,journal,logs,cid,label='stopped-case',cleanup=True)
        owned_case(stopped,reg,domain,cid,name,op['nonce'])
        state=stopped['State'];require(state['Status']=='exited' and state['Running'] is False and state['Pid']==0
            and state['ExitCode']==exit_code and not state['Dead'] and not state['Restarting'] and not state['OOMKilled'])
        require(all(stopped[k]==created[k] for k in ('Id','Name','Image','Config','HostConfig','Mounts','Created')))
        require(stamp(created['Created'])<=stamp(state['StartedAt'])<=stamp(state['FinishedAt'])
            and stamp(state['FinishedAt'])-stamp(state['StartedAt'])<=case['timeout_seconds']
            and stamp(state['FinishedAt'])<=stamp(reg['expires_at']))
        write_new(case_root/'stdout',stdout);write_new(case_root/'stderr',stderr);write_new(case_root/'stopped.json',stopped_raw)
        removed,remove_err,remove_code=tool(op,journal,logs,'remove-case',['rm',cid],cleanup=True)
        absent,absent_err,absent_code=tool(op,journal,logs,'confirm-case-absence',['inspect',cid],allowed=(1,),cleanup=True)
        require(removed== (cid+'\n').encode() and remove_err==b''
            and container_absent(absent_code,absent,absent_err,cid))
        cleanup=dict(format='linux-quality-case-cleanup/2',intent_sha256=digest(canonical(intent)),cid=cid,
            stopped_sha256=digest(stopped_raw),recorder_sha256=reg['recorder_sha256'],state='complete',
            attach_exit_code=exit_code,stdout_eof=True,stderr_eof=True,remove_command=['rm',cid],remove_exit_code=remove_code,
            remove_stdout=removed.decode(),remove_stderr=remove_err.decode(),absent_command=['inspect',cid],
            absent_exit_code=absent_code,absent_stdout=absent.decode(),absent_stderr=absent_err.decode())
        write_new(case_root/'cleanup.json',canonical(cleanup))
        op['state']='complete';op['pending_effect']=None;save(journal,op)
        terminal=dict(operation_sha256=digest(read(journal)),format='linux-quality-case-terminal/2',intent_sha256=digest(canonical(intent)),state='complete',
            cid=cid,container_name=name,started_at=state['StartedAt'],finished_at=state['FinishedAt'],exit_code=exit_code,
            timed_out=False,output_limit_exceeded=False,created_sha256=digest(created_raw),
            stopped_sha256=digest(stopped_raw),cleanup_sha256=digest(canonical(cleanup)),
            stdout_sha256=digest(stdout),stdout_size=len(stdout),stderr_sha256=digest(stderr),stderr_size=len(stderr))
        write_new(case_root/'terminal.json',canonical(terminal))
        return terminal
    except BaseException as error:
        original_error=type(error).__name__;op['state']='unknown'
        try:save(journal,op)
        except BaseException:pass
        raise
    finally:
        if original_error is not None:
            # Cleanup is allowed after expiry, but NEVER repairs unknown/truncated
            # evidence or starts another case. Only a verified original CID is used.
            try:
                if cid is None:
                    observed,_=inspect(op,journal,logs,name,label='unknown-create-readonly',cleanup=True)
                    guessed=hash_value(observed['Id']);owned_case(observed,reg,domain,guessed,name,op['nonce'])
                    # Read-only reconciliation only; do not adopt/delete this ID.
                else:
                    observed,_=inspect(op,journal,logs,cid,label='cleanup-original-inspect',cleanup=True)
                    owned_case(observed,reg,domain,cid,name,op['nonce'])
                    if observed['State']['Running']:
                        tool(op,journal,logs,'cleanup-original-stop',['stop','--time=2',cid],timeout=10,cleanup=True)
                    stopped,_=inspect(op,journal,logs,cid,label='cleanup-original-stopped',cleanup=True)
                    owned_case(stopped,reg,domain,cid,name,op['nonce'])
                    require(stopped['State']['Running'] is False and stopped['State']['Pid']==0)
                    tool(op,journal,logs,'cleanup-original-remove',['rm',cid],cleanup=True)
                    tool(op,journal,logs,'cleanup-original-absence',['inspect',cid],allowed=(1,),cleanup=True)
            except BaseException:pass
            op['state']='unknown'
            try:save(journal,op)
            except BaseException:pass


def main():
    require(len(sys.argv)==3 and sys.argv[1] in ('prepare','record'));pin=hash_value(sys.argv[2])
    dependencies()
    lock=os.open(T/'recorder.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        require(stat.S_ISREG(os.fstat(lock).st_mode) and os.fstat(lock).st_nlink==1)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        result=prepare(pin) if sys.argv[1]=='prepare' else record(pin)
        print(json.dumps(dict(phase=sys.argv[1],state='recorded',result_sha256=digest(canonical(result)),
            execution_admitted=False,engineering_accepted=False)))
    finally:os.close(lock)


if __name__=='__main__':
    def stopping(signum,frame):STOP[0]=True
    signal.signal(signal.SIGTERM,stopping);signal.signal(signal.SIGINT,stopping)
    try:main()
    except BaseException as error:
        print(json.dumps(dict(state='blocked',error_type=type(error).__name__,execution_admitted=False)),file=sys.stderr)
        raise SystemExit(2)
