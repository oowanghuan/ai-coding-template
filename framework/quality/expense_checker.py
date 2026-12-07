"""Fixed six-case expense smoke producer; SOURCE, not an admitted launcher.

The trusted caller must first independently admit the exact Linux/bwrap/cgroup
boundary, authenticate the external review and original source-stop receipt,
and stage an immutable /input. Hashes below bind bytes, not their authority.
The candidate never receives oracle, review, receipt or outer record paths.
Only a manifest SHA is accepted; no arbitrary command, path or callback API.
A completed report records smoke observations, never engineering acceptance or
proof that a process-group wait stopped all native writers. No Store mutation.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import selectors
import signal
import stat
import subprocess
import sys
import time

INPUT = Path('/input')
OUTPUT = Path('/output/expense-check')
BWRAP = Path('/usr/bin/bwrap')
PYTHON = Path('/usr/bin/python3.14')
ORACLE_SHA = 'ff1a764b547f1a0c80fe5b318d5156b2675446298cc104a8a0166da099a909ff'
PYTHON_SHA = 'b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700'
BWRAP_SHA = '523da3e7399044be5163aee6f57a77a6bef7454376e28f0a0627920bae1b76b6'
IDS = ('ordinary_and_negative', 'decimal_precision', 'unicode_crlf', 'empty_table',
       'invalid_amount_preserves_output', 'invalid_header_no_output')
HASH = re.compile(r'[0-9a-f]{64}\Z')
LIMIT = 1024 * 1024


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(',', ':')) + '\n').encode()


def unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate JSON field')
        value[key] = item
    return value


def parsed(raw):
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def directory(path):
    """Reject symlink ancestors; callers own/protect these fixed directories."""
    for item in reversed((path, *path.parents)):
        st = item.lstat()
        if not stat.S_ISDIR(st.st_mode):
            raise ValueError('directory identity required')
    return path.stat().st_dev, path.stat().st_ino


def read(path, limit=LIMIT):
    parent = directory(path.parent)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
            raise ValueError('bounded unlinked regular file required')
        raw = bytearray()
        while len(raw) <= limit:
            part = os.read(fd, min(65536, limit + 1 - len(raw)))
            if not part:
                break
            raw.extend(part)
        after = os.fstat(fd)
        current = path.lstat()
        keys = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns', 'st_nlink')
        if len(raw) > limit or any(getattr(before, key) != getattr(after, key) or
                                  getattr(after, key) != getattr(current, key) for key in keys):
            raise ValueError('file changed during read')
        if parent != directory(path.parent):
            raise ValueError('directory changed during read')
        return bytes(raw)
    finally:
        os.close(fd)


def save(path, raw):
    directory(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, 'wb', closefd=False) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(fd)
    finally:
        os.close(fd)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def load_manifest(pin):
    if type(pin) is not str or not HASH.fullmatch(pin):
        raise ValueError('external exact manifest pin required')
    raw = read(INPUT / 'expense-check.json')
    if digest(raw) != pin:
        raise ValueError('manifest changed')
    value = parsed(raw)
    fields = {'format', 'profile', 'run_id', 'operation_id', 'invocation_id',
              'assignment_id', 'workspace_id', 'checkpoint_id', 'checkpoint_sha256', 'checkpoint_record_sha256',
              'binding_sha256', 'artifact_sha256', 'oracle_sha256',
              'source_receipt_sha256', 'domain_evidence_sha256', 'invocation_intent_sha256',
              'domain_review_sha256', 'python_sha256', 'bwrap_sha256'}
    if type(value) is not dict or set(value) != fields:
        raise ValueError('fixed manifest shape required')
    if value['format'] not in ('expense-check-input/1','expense-check-input/2') or value['profile'] != 'ubuntu-expense-summary/1':
        raise ValueError('wrong fixed task')
    for key in fields:
        if key.endswith('_sha256'):
            if type(value[key]) is not str or not HASH.fullmatch(value[key]):
                raise ValueError('invalid digest')
        elif key.endswith('_id'):
            if type(value[key]) is not str or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,160}', value[key]):
                raise ValueError('invalid original identity')
    if value['oracle_sha256'] != ORACLE_SHA or value['bwrap_sha256'] != BWRAP_SHA or value['python_sha256'] != PYTHON_SHA:
        raise ValueError('unexpected fixed oracle/tool')
    files = {'expense-check.json': raw}
    for name, key in [('subject/expense_summary.py', 'artifact_sha256'),
                      ('acceptance-cases.json', 'oracle_sha256'),
                      ('source-receipt.json', 'source_receipt_sha256'),
                      ('domain-review.json', 'domain_review_sha256'),
                      ('checkpoint.json', 'checkpoint_sha256'),
                      ('checkpoint-record.json', 'checkpoint_record_sha256'), ('binding.json', 'binding_sha256')]:
        files[name] = read(INPUT / name)
        if digest(files[name]) != value[key]:
            raise ValueError('original input mismatch: ' + name)
    observed = parsed(files['source-receipt.json'])
    if type(observed) is not dict or type(observed.get('registration')) is not dict:
        raise ValueError('original observation required')
    registration = observed['registration']
    authority = registration.get('authority', {})
    if type(authority) is not dict:
        raise ValueError('original authority required')
    source_version=value['format'].rsplit('/',1)[1]
    if (observed.get('format') != 'native-cgroup-observation/'+source_version or
            observed.get('evidence_sha256') != value['domain_evidence_sha256'] or
            registration.get('invocation_id') != value['invocation_id'] or
            registration.get('binding_sha256') != value['binding_sha256'] or
            registration.get('intent_sha256') != value['invocation_intent_sha256'] or
            authority.get('assignment_id') != value['assignment_id'] or
            authority.get('workspace_id') != value['workspace_id'] or
            observed.get('original_domain_empty') is not True or
            observed.get('original_domain_removed') is not True or
            observed.get('writer_stop_confirmed') is not False or
            observed.get('external_effects') != 'unverified' or
            observed.get('execution_admitted') is not False):
        raise ValueError('original source observation binding required')
    if source_version=='2':
        # v2 is an explicitly exported original service observation, not a
        # changed interpretation of an old app.slice receipt. The capture
        # producer replays the four raw generation/layout records; these eight
        # checker inputs carry their pinned observation, not OS admission.
        service=registration.get('service')
        names={'service-unit-observation','service-layout-intent','service-leaf-created','service-layout-observed'}
        if (registration.get('format')!='native-cgroup-registration/2' or type(service) is not dict
                or service.get('format')!='native-user-service-generation/1'
                or service.get('unit')!='v4-native-first-delivery-20261207.service'
                or type(service.get('records_sha256')) is not dict or set(service['records_sha256'])!=names
                or any(type(pin) is not str or not HASH.fullmatch(pin) for pin in service['records_sha256'].values())):
            raise ValueError('original service generation required')
    elif registration.get('format')=='native-cgroup-registration/2' or 'service' in registration:
        raise ValueError('service observation cannot downgrade to v1')
    checkpoint = parsed(files['checkpoint.json'])
    record = parsed(files['checkpoint-record.json'])
    if type(checkpoint) is not dict or type(record) is not dict:
        raise ValueError('original checkpoint required')
    context = checkpoint.get('context', {})
    file_map = checkpoint.get('files', {})
    entry = file_map.get('expense_summary.py', {}) if type(file_map) is dict else {}
    if (checkpoint.get('format') != 'recovery-checkpoint/1' or type(context) is not dict or
            type(entry) is not dict or entry.get('sha256') != value['artifact_sha256'] or
            type(entry.get('size')) is not int or entry['size'] != len(files['subject/expense_summary.py']) or
            context.get('assignment_ref') != value['assignment_id'] or
            type(authority.get('epoch')) is not int or type(authority.get('token')) is not int or
            authority['epoch'] < 1 or authority['token'] < 1 or
            type(context.get('authority_epoch')) is not int or
            type(context.get('fencing_token')) is not int or
            context.get('authority_epoch') != authority['epoch'] or
            context.get('fencing_token') != authority['token'] or
            record.get('id') != value['checkpoint_id'] or
            record.get('assignment_ref') != value['assignment_id'] or
            record.get('uncommitted') != [{'location': '.ai-org/checkpoints/' + value['checkpoint_id'],
                                           'sha256': value['checkpoint_sha256']}]):
        raise ValueError('root artifact and original checkpoint binding required')
    descriptor = parsed(files['binding.json'])
    if (type(descriptor) is not dict or set(descriptor) !=
            {'argv', 'cwd', 'environment', 'pins', 'selection', 'launch_domain'} or
            files['binding.json'] != encoded(descriptor)[:-1] or
            type(descriptor['argv']) is not list or not descriptor['argv'] or
            any(type(arg) is not str or '\0' in arg for arg in descriptor['argv']) or
            type(descriptor['environment']) is not dict or
            any(type(k) is not str or type(v) is not str for k, v in descriptor['environment'].items()) or
            type(descriptor['pins']) is not dict or not descriptor['pins'] or
            any(type(k) is not str or type(v) is not str or not HASH.fullmatch(v)
                for k, v in descriptor['pins'].items()) or
            type(descriptor['selection']) is not dict or
            type(descriptor['launch_domain']) is not str or
            not Path(descriptor['launch_domain']).is_absolute() or
            descriptor['cwd'] != registration.get('workspace') or
            type(descriptor['cwd']) is not str or
            not Path(descriptor['cwd']).is_absolute() or
            Path(descriptor['cwd']).parts[-3:] != ('.ai-org', 'workspaces', value['workspace_id'])):
        raise ValueError('exact original ProcessExecutor canonical binding required')
    # ProcessExecutor.binding hashes these six canonical fields without newline.
    # binding.json is a trusted export of that original descriptor, not a new
    # arbitrary JSON file whose hash can replace the execution fingerprint.
    # This is consistency only. It does not authenticate a receipt or establish
    # escape prevention / all-writer stop. Exact external admission remains due.
    oracle = parsed(files['acceptance-cases.json'])
    if oracle['format'] != 'fixed-cli-smoke-cases/1' or tuple(c['id'] for c in oracle['cases']) != IDS:
        raise ValueError('exact six cases required')
    return value, files, oracle['cases']


def command(case_root, status_fd):
    """Literal isolated child view. No /input, /output, oracle or host home."""
    return [str(BWRAP), '--json-status-fd', str(status_fd), '--unshare-user',
            '--unshare-pid', '--unshare-net', '--unshare-ipc', '--unshare-uts',
            '--unshare-cgroup', '--die-with-parent', '--new-session',
            '--cap-drop', 'ALL', '--clearenv', '--setenv', 'PATH', '/usr/bin',
            '--setenv', 'HOME', '/tmp', '--setenv', 'LANG', 'C.UTF-8',
            '--dir', '/usr', '--dir', '/usr/bin', '--dir', '/usr/lib',
            '--ro-bind', str(PYTHON), '/usr/bin/python3.14',
            '--ro-bind', '/usr/lib/python3.14', '/usr/lib/python3.14',
            '--ro-bind', '/usr/lib/x86_64-linux-gnu', '/usr/lib/x86_64-linux-gnu',
            '--symlink', 'usr/lib', '/lib',
            '--symlink', 'usr/lib/x86_64-linux-gnu', '/lib64',
            '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp', '--dir', '/case',
            '--ro-bind', str(INPUT / 'subject/expense_summary.py'), '/case/expense_summary.py',
            '--ro-bind', str(case_root / 'input.csv'), '/case/input.csv',
            '--bind', str(case_root / 'work'), '/work', '--chdir', '/work',
            '--', '/usr/bin/python3.14', '-I', '-B', '-S', '/case/expense_summary.py',
            '/case/input.csv', '--output', '/work/output.json']


def limits():
    resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_AS, (256 * LIMIT, 256 * LIMIT))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))


def capture(case_root, operation_id, input_sha256):
    """Bounded actual bwrap call, not a replaceable public executor callback."""
    streams = {'stdout': bytearray(), 'stderr': bytearray(), 'status': bytearray()}
    status_read, status_write = os.pipe()
    argv = command(case_root, status_write)
    result = dict(exit_code=None, eof=False, reaped=False, stop_reason=None,
                  whole_domain_stop='not_asserted', duration_seconds=None,
                  attempted_at_ns=time.time_ns(), finished_at_ns=None, supervisor_pid=None,
                  launch_attempted=False, output_limit_exceeded=False, timed_out=False, cleanup_errors=[])
    started = time.monotonic()
    process = None
    selector = selectors.DefaultSelector()
    try:
        save(case_root / 'intent.json', encoded(dict(operation_id=operation_id, argv=argv,
             input_sha256=input_sha256, state='attempted')))
        if time.monotonic() >= started + 10:
            raise TimeoutError('case deadline before launch')
        result['launch_attempted'] = True
        process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'},
                                   cwd='/', start_new_session=True, close_fds=True, pass_fds=(status_write,), preexec_fn=limits)
        result['supervisor_pid'] = process.pid
        closed_write = status_write
        status_write = None  # close errors have unknown effects; never blindly close this FD again.
        os.close(closed_write)
        os.set_blocking(status_read, False)
        selector.register(status_read, selectors.EVENT_READ, 'status')
        for name in ('stdout', 'stderr'):
            stream = getattr(process, name)
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, name)
        deadline = started + 10
        while selector.get_map():
            if time.monotonic() >= deadline:
                raise TimeoutError('case deadline')
            for key, _ in selector.select(min(.1, max(0, deadline - time.monotonic()))):
                raw = os.read(key.fd, 65536)
                if not raw:
                    selector.unregister(key.fileobj)
                    continue
                remaining = (16384 if key.data == 'status' else LIMIT) - len(streams[key.data])
                streams[key.data].extend(raw[:remaining])
                if len(raw) > remaining:
                    result['output_limit_exceeded'] = True
                    raise ValueError('output limit')
        result['eof'] = True
        result['exit_code'] = process.wait(timeout=max(.01, deadline - time.monotonic()))
        if time.monotonic() > deadline:
            raise TimeoutError('case deadline')
        result['reaped'] = True
    except Exception as exc:
        result['stop_reason'] = type(exc).__name__
        result['timed_out'] = isinstance(exc, (TimeoutError, subprocess.TimeoutExpired))
    finally:
        def cleanup_error(step, exc):
            result['cleanup_errors'].append(dict(step=step, error_type=type(exc).__name__,
                                                errno=getattr(exc, 'errno', None)))
            if result['stop_reason'] is None:
                result['stop_reason'] = 'CleanupError'

        if process is not None and not result['reaped']:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # Group absence alone is never marked as reap or EOF.
            except Exception as exc:
                cleanup_error('kill-original-group', exc)
            try:
                process.wait(timeout=3)
                result['reaped'] = True  # Only the owned handle returning proves this.
            except Exception as exc:
                cleanup_error('wait-original-child', exc)
        # All cleanup attempts are independent. A failing close must not prevent
        # other closes or discard bytes already collected before the failure.
        try:
            selector.close()
        except Exception as exc:
            cleanup_error('close-selector', exc)
        for label, fd in [('close-status-read', status_read), ('close-status-write', status_write)]:
            if fd is not None:
                try:
                    os.close(fd)
                except Exception as exc:
                    cleanup_error(label, exc)
        if process is not None:
            for label in ('stdout', 'stderr'):
                try:
                    getattr(process, label).close()
                except Exception as exc:
                    cleanup_error('close-' + label, exc)
        result['duration_seconds'] = round(time.monotonic() - started, 6)
        result['finished_at_ns'] = time.time_ns()
    return result, bytes(streams['stdout']), bytes(streams['stderr']), bytes(streams['status'])


def launch_status(raw, exit_code):
    """Trusted bwrap FD, closed in sandbox child, distinct from candidate stdout.

    v0.11 source report_child_exit_status emits exit-code only after successful
    exec; the original bytes remain required evidence. Exact installed version
    and real pipe behavior must still be checked during boundary admission.
    """
    try:
        lines = raw.splitlines()
        if len(lines) != 2:
            return False
        start, end = [parsed(line) for line in lines]
        return (type(start) is dict and type(start.get('child-pid')) is int and
                start['child-pid'] > 0 and type(end) is dict and set(end) == {'exit-code'} and
                type(end['exit-code']) is int and end['exit-code'] == exit_code and
                type(exit_code) is int and 0 <= exit_code < 126)
    except (ValueError, TypeError, UnicodeError):
        return False


def case_result(case, observation, stderr, output, status):
    """Independent expected values are exclusively the pinned oracle."""
    code = observation['exit_code']
    if (observation['stop_reason'] is not None or observation.get('cleanup_errors') or not observation['reaped'] or
            not observation['eof'] or type(code) is not int or code < 0 or
            not launch_status(status, code)):
        return 'unverifiable'
    if case['exit'] == 0:
        try:
            good = code == 0 and output is not None and parsed(output) == case['expected']
        except (ValueError, UnicodeError):
            good = False
    elif 'preexisting_output' in case:
        good = code != 0 and bool(stderr) and output == case['preexisting_output'].encode()
    else:
        good = code != 0 and bool(stderr) and output is None
    return 'passed' if good else 'failed'


def run(pin):
    manifest, original, cases = load_manifest(pin)
    if sys.platform != 'linux' or os.geteuid() == 0:
        raise ValueError('reviewed nonroot Linux checker required')
    for tool, key in [(BWRAP, 'bwrap_sha256'), (PYTHON, 'python_sha256')]:
        if digest(read(tool, 32 * LIMIT)) != manifest[key]:
            raise ValueError('runtime binary changed')
    directory(OUTPUT.parent)
    OUTPUT.mkdir(mode=0o700)  # Existing/partial attempt is never overwritten.
    identity = directory(OUTPUT)
    save(OUTPUT / 'intent.json', encoded(dict(format='expense-check-intent/1',
         manifest_sha256=pin, original=manifest, cases=list(IDS), state='attempted')))
    outcomes = []
    try:
        for case in cases:
            for name, raw in original.items():
                if read(INPUT / name) != raw:
                    raise ValueError('original input changed')
            root = OUTPUT / case['id']
            root.mkdir(mode=0o700)
            (root / 'work').mkdir(mode=0o700)
            save(root / 'input.csv', case['csv'].encode())
            if 'preexisting_output' in case:
                save(root / 'work/output.json', case['preexisting_output'].encode())
            work_identity = directory(root / 'work')
            observation, stdout, stderr, status_raw = capture(root,
                manifest['operation_id'] + ':' + case['id'], digest(case['csv'].encode()))
            save(root / 'stdout', stdout)
            save(root / 'stderr', stderr)
            save(root / 'bwrap-status', status_raw)
            output = None
            try:
                if work_identity != directory(root / 'work') or read(root / 'input.csv') != case['csv'].encode():
                    raise ValueError('case input/directory changed')
                if set(p.name for p in (root / 'work').iterdir()) - {'output.json'}:
                    raise ValueError('unexpected output')
                if os.path.lexists(root / 'work/output.json'):
                    output = read(root / 'work/output.json')
                    save(root / 'output.raw', output)
                for name, raw in original.items():
                    if read(INPUT / name) != raw:
                        raise ValueError('original input changed')
                status = case_result(case, observation, stderr, output, status_raw)
            except (ValueError, OSError) as exc:
                observation['validation_error'] = type(exc).__name__
                status = 'unverifiable'
            row = dict(case_id=case['id'], status=status, process=observation,
                       stdout_sha256=digest(stdout), stderr_sha256=digest(stderr),
                       bwrap_status_sha256=digest(status_raw),
                       stdout_size=len(stdout), stderr_size=len(stderr),
                       output_sha256=digest(output) if output is not None else None)
            save(root / 'terminal.json', encoded(row))
            outcomes.append(row)
            if status == 'unverifiable':
                break
        if identity != directory(OUTPUT):
            raise ValueError('record root replaced')
        report = dict(format='expense-check-result/1', manifest_sha256=pin,
                      original=manifest, cases=outcomes, total=6,
                      passed=sum(c['status'] == 'passed' for c in outcomes),
                      status=('observed' if len(outcomes) == 6 and
                              all(case['status'] in ('passed', 'failed') for case in outcomes)
                              else 'incomplete'),
                      engineering_accepted=False, source_stop_verified=False,
                      checker_domain_admission='not_asserted')
        save(OUTPUT / 'result.json', encoded(report))
        return report
    except Exception as exc:
        save(OUTPUT / 'unknown.json', encoded(dict(error_type=type(exc).__name__,
             manifest_sha256=pin, completed_cases=len(outcomes), retry_allowed=False)))
        raise


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('one externally reviewed manifest SHA required')
    report = run(sys.argv[1])
    print(json.dumps(dict(format=report['format'], status=report['status'],
                         passed=report['passed'], total=6, engineering_accepted=False)))
