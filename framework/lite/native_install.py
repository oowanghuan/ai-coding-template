"""Fixed first product installation; never the Project Lead's PMO state.

Trusted, source-only deployment entry for the original Ubuntu native task. BASE
must already exist in the separately admitted deployment. Only its three fixed
children below are owned here; existing control/invocation records are untouched.
No listener, grant, worker registration, model or checker starts here. The
ordinary bootstrap template's budget remains unknown.

The external setup hash identifies original input, not approval or OS admission.
A cooperative lifecycle lock serializes these entry points. It does not exclude
unrelated writers, hostile same-UID changes or whole-history rollback. Unknown
Git/install effects remain on disk; absence of a receipt never permits a new ID.
Only an already committed original install can be reconciled without re-applying.
"""
from contextlib import contextmanager
import copy
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from framework.adapters.native_cgroup import BASE
from framework.lite.console_native_app import NativeConsoleApp
from framework.lite.native_task import PROFILE
from framework.local import bootstrap
from framework.local.storage import canonical, fingerprint
from framework.local.store import Store

PROJECT_ID = 'ubuntu-expense-summary'
BOOTSTRAP_ID = 'ubuntu-expense-summary-20261207'
README = (b'# Expense summary\n\n'
          b'Fixed native coding task: expense_summary.py, README.md, and '
          b'tests/test_expense_summary.py.\n'
          b'Installation grants no execution or acceptance rights.\n')
HASH = re.compile(r'[0-9a-f]{64}\Z')
LIMIT = 4 * 1024 * 1024


def _require(value):
    if not value:
        raise ValueError('original native installation requires reconciliation')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _directory(path):
    path = Path(path).absolute()
    _require(not any(p.is_symlink() for p in (path, *path.parents)))
    info = path.stat()
    _require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
             and not info.st_mode & 0o077)
    return (info.st_dev, info.st_ino)


def _read(path):
    _require(not any(p.is_symlink() for p in (path, *path.parents)))
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                 and before.st_uid == os.geteuid() and before.st_size <= LIMIT)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(LIMIT + 1)
        after = os.fstat(fd)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_nlink,
                              s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        _require(identity(before) == identity(after) == identity(path.stat(follow_symlinks=False))
                 and len(raw) == before.st_size)
        return raw
    finally:
        os.close(fd)


def _sync(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _save(path, raw):
    _require(type(raw) is bytes and len(raw) <= LIMIT)
    _directory(path.parent)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                          | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600), 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    _sync(path.parent)


def _json(path):
    raw = _read(path)
    value = json.loads(raw)
    _require(canonical(value) == raw)
    return value


def _setup(raw, pin):
    _require(type(raw) is bytes and len(raw) <= 65536 and type(pin) is str
             and HASH.fullmatch(pin) and _sha(raw) == pin)
    value = json.loads(raw)
    _require(type(value) is dict and set(value) == {
        'format', 'operation_id', 'project_id', 'actor', 'task_profile',
        'bootstrap_id', 'baseline_time', 'baseline_sha256'})
    _require(canonical(value) == raw and value['format'] == 'native-product-setup/1'
             and value['project_id'] == PROJECT_ID and value['task_profile'] == PROFILE
             and value['bootstrap_id'] == BOOTSTRAP_ID
             and value['baseline_sha256'] == _sha(README))
    _require(type(value['operation_id']) is str and re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', value['operation_id'])
             and type(value['actor']) is str and re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', value['actor'])
             and type(value['baseline_time']) is str)
    stamp = datetime.strptime(value['baseline_time'], '%Y-%m-%dT%H:%M:%SZ')
    _require(stamp.strftime('%Y-%m-%dT%H:%M:%SZ') == value['baseline_time'])
    return value


@contextmanager
def _locked(*, create=False):
    base_identity = _directory(BASE)
    folder = BASE / 'installation'
    if create:
        folder.mkdir(mode=0o700)  # Never fresh over previous/partial provenance.
        _sync(BASE)
    identity = _directory(folder)
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC
    if create:
        flags |= os.O_CREAT | os.O_EXCL
    fd = os.open(folder / 'lifecycle.lock', flags, 0o600)
    pid = os.getpid()
    try:
        info = os.fstat(fd)
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == 0
                 and info.st_uid == os.geteuid())
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _sync(folder)

        def guard():
            _require(os.getpid() == pid and _directory(BASE) == base_identity
                     and _directory(folder) == identity
                     and os.fstat(fd) == (folder / 'lifecycle.lock').stat(follow_symlinks=False))

        guard()
        yield folder, guard
        guard()
    finally:
        # Closing a fork child's inherited descriptor must not LOCK_UN its parent.
        os.close(fd)


def _commands():
    prefix = ['/usr/bin/git', '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgsign=false']
    return [prefix + ['init', '--quiet', '--template=', '--initial-branch=main'],
            prefix + ['add', '--', 'README.md'],
            prefix + ['-c', 'user.name=V4 Native Product', '-c', 'user.email=native@example.invalid',
                      'commit', '--quiet', '-m', 'Initialize fixed native product'],
            prefix + ['rev-parse', 'HEAD']]


def _git_environment(setup):
    return dict(PATH='/usr/bin:/bin', HOME=str(BASE / 'installation' / 'no-home'), LANG='C', LC_ALL='C',
                GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null', GIT_TERMINAL_PROMPT='0',
                GIT_AUTHOR_DATE=setup['baseline_time'], GIT_COMMITTER_DATE=setup['baseline_time'])


def _prepared(folder, raw, pin):
    names = {'lifecycle.lock', 'setup.json', 'prepare-intent.json', 'plan.json', 'prepared.json'}
    names |= {'git-%02d.%s' % (i, suffix) for i in range(4)
              for suffix in ('intent.json', 'result.json', 'stdout', 'stderr')}
    _require(names <= set(os.listdir(folder))
        and set(os.listdir(folder)) <= names | {'apply-intent.json', 'installed.json', 'open-intent.json'})
    _require(_read(folder / 'setup.json') == raw)
    setup = _setup(raw, pin)
    intent = _json(folder / 'prepare-intent.json')
    _require(intent == dict(format='native-install-intent/1', setup_sha256=pin,
        operation_id=setup['operation_id'], project_root=str(BASE / 'project'),
        commands=_commands(), environment=_git_environment(setup)))
    saved = _json(folder / 'prepared.json')
    proposed = _json(folder / 'plan.json')
    bootstrap.verify_plan(proposed, proposed['plan_sha256'])
    _require(saved == dict(format='native-install-prepared/1', setup_sha256=pin,
        plan_sha256=proposed['plan_sha256'], plan_file_sha256=_sha(_read(folder / 'plan.json')),
        baseline_sha=saved.get('baseline_sha')))
    _require(type(saved['baseline_sha']) is str and re.fullmatch(r'[0-9a-f]{40}', saved['baseline_sha'])
        and proposed['target'] == str(BASE / 'project') and proposed['mode'] == 'import')
    state = json.loads(bootstrap.verify_plan(proposed, proposed['plan_sha256'])['.ai-org/state.json'])
    _require(state['snapshot']['project']['id'] == PROJECT_ID
        and state['snapshot']['project']['owner_principals'] == [setup['actor']]
        and state['snapshot']['project']['budget'] == 'unknown'
        and state['snapshot']['work_packages'][0]['baseline_sha'] == saved['baseline_sha'])
    for index, argv in enumerate(_commands()):
        stem = folder / ('git-%02d' % index)
        original = _json(stem.with_suffix('.intent.json'))
        result = _json(stem.with_suffix('.result.json'))
        stdout, stderr = _read(stem.with_suffix('.stdout')), _read(stem.with_suffix('.stderr'))
        _require(original == dict(argv=argv, cwd=str(BASE / 'project'), setup_sha256=pin))
        _require(type(result.get('exit_code')) is int
            and result == dict(exit_code=0, stdout_sha256=_sha(stdout), stderr_sha256=_sha(stderr)))
        if index == 3:
            _require(stdout == (saved['baseline_sha'] + '\n').encode())
    _directory(BASE / 'project')
    _directory(BASE / 'console-inputs')
    return setup, proposed, state


def prepare_native_install(*, original_setup_bytes, expected_sha256):
    """Create only a NEW fixed product, preserving each intent before effects.

    Repeating a completed prepare reads the original plan; an incomplete prepare
    blocks without another Git command, plan generation or cleanup.
    """
    setup = _setup(original_setup_bytes, expected_sha256)
    _directory(BASE)
    folder = BASE / 'installation'
    if os.path.lexists(folder):
        with _locked() as (folder, guard):
            _, proposed, _ = _prepared(folder, original_setup_bytes, expected_sha256)
            guard()
            return copy.deepcopy(proposed)
    _require(not os.path.lexists(BASE / 'project') and not os.path.lexists(BASE / 'console-inputs'))
    with _locked(create=True) as (folder, guard):
        _save(folder / 'setup.json', original_setup_bytes)
        _save(folder / 'prepare-intent.json', canonical(dict(format='native-install-intent/1',
            setup_sha256=expected_sha256, operation_id=setup['operation_id'],
            project_root=str(BASE / 'project'), commands=_commands(), environment=_git_environment(setup))))
        guard()
        project = BASE / 'project'
        project.mkdir(mode=0o700)
        (BASE / 'console-inputs').mkdir(mode=0o700)
        _sync(BASE)
        _save(project / 'README.md', README)
        for index, argv in enumerate(_commands()):
            stem = folder / ('git-%02d' % index)
            _save(stem.with_suffix('.intent.json'), canonical(dict(
                argv=argv, cwd=str(project), setup_sha256=expected_sha256)))
            guard()
            try:
                result = subprocess.run(argv, cwd=project, env=_git_environment(setup),
                                        stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
            except (OSError, subprocess.TimeoutExpired) as exc:
                # No replay: preserve even partial timeout output and the original intent.
                _save(stem.with_suffix('.stdout'), getattr(exc, 'stdout', None) or b'')
                _save(stem.with_suffix('.stderr'), getattr(exc, 'stderr', None) or b'')
                _save(stem.with_suffix('.result.json'), canonical(dict(
                    state='unknown', error_type=type(exc).__name__)))
                raise
            _save(stem.with_suffix('.stdout'), result.stdout)
            _save(stem.with_suffix('.stderr'), result.stderr)
            _save(stem.with_suffix('.result.json'), canonical(dict(exit_code=result.returncode,
                stdout_sha256=_sha(result.stdout), stderr_sha256=_sha(result.stderr))))
            _require(type(result.returncode) is int and result.returncode == 0)
        baseline = result.stdout.decode('ascii').rstrip('\n')
        _require(re.fullmatch(r'[0-9a-f]{40}', baseline))
        guard()
        proposed = bootstrap.plan(project, 'import', PROJECT_ID, setup['actor'])
        _save(folder / 'plan.json', canonical(proposed))
        _save(folder / 'prepared.json', canonical(dict(format='native-install-prepared/1',
            setup_sha256=expected_sha256, plan_sha256=proposed['plan_sha256'],
            plan_file_sha256=_sha(canonical(proposed)), baseline_sha=baseline)))
        _prepared(folder, original_setup_bytes, expected_sha256)
        return copy.deepcopy(proposed)


def _committed(folder, setup, proposed, expected_sha256):
    """Observe original installation; never rewrite a live Store snapshot."""
    project = BASE / 'project'
    _require(_json(folder / 'apply-intent.json') == dict(format='native-install-apply/1',
        setup_sha256=expected_sha256, plan_sha256=proposed['plan_sha256'],
        installation_operation_id=proposed['operation_id']))
    receipt_path = project / '.ai-org/installations' / (proposed['operation_id'] + '.json')
    receipt_raw = _read(receipt_path)
    receipt = json.loads(receipt_raw)
    journal = json.loads(_read(project / '.ai-org/install-journal.json'))
    _require(receipt['state'] == 'committed' and receipt['transaction_id'] == proposed['operation_id']
        and receipt['plan_sha256'] == proposed['plan_sha256']
        and journal == dict(state='committed', transaction_id=proposed['operation_id'], guide=proposed['guide']))
    state = Store(project).inspect()['state']
    _require(state['snapshot']['project']['id'] == PROJECT_ID
        and setup['actor'] in state['snapshot']['project']['owner_principals'])
    expected = dict(format='native-product-installation/1', setup_sha256=expected_sha256,
        operation_id=setup['operation_id'], plan_sha256=proposed['plan_sha256'],
        installation_operation_id=proposed['operation_id'], receipt_sha256=_sha(receipt_raw),
        store_id=state['store_id'], project_id=PROJECT_ID, project_root=str(project),
        execution_authorized=False)
    if os.path.lexists(folder / 'installed.json'):
        _require(_json(folder / 'installed.json') == expected)
    else:
        # Only the original installation's initial Store may close a lost reply.
        initial = json.loads(bootstrap.verify_plan(proposed, proposed['plan_sha256'])['.ai-org/state.json'])
        _require(state == initial)
    return expected


def apply_native_install(*, original_setup_bytes, expected_sha256, plan_sha256):
    _setup(original_setup_bytes, expected_sha256)
    with _locked() as (folder, guard):
        setup, proposed, _ = _prepared(folder, original_setup_bytes, expected_sha256)
        _require(type(plan_sha256) is str and plan_sha256 == proposed['plan_sha256'])
        intent = dict(format='native-install-apply/1', setup_sha256=expected_sha256,
                      plan_sha256=plan_sha256, installation_operation_id=proposed['operation_id'])
        if os.path.lexists(folder / 'apply-intent.json'):
            _require(_json(folder / 'apply-intent.json') == intent)
            result = _committed(folder, setup, proposed, expected_sha256)
        else:
            _require(not os.path.lexists(folder / 'installed.json'))
            _save(folder / 'apply-intent.json', canonical(intent))
            guard()
            bootstrap.apply(BASE / 'project', proposed, plan_sha256)
            guard()
            result = _committed(folder, setup, proposed, expected_sha256)
        if not os.path.lexists(folder / 'installed.json'):
            _save(folder / 'installed.json', canonical(result))
        return copy.deepcopy(result)


def open_native_app(*, original_setup_bytes, expected_sha256, launcher=None, worker=None):
    """Return the existing trusted caller, no socket, grant or execution.

    The caller closes the returned NativeConsoleApp. Once first-open intent is
    durable, restoration ALWAYS uses fresh=False; incomplete input chains block.
    """
    _setup(original_setup_bytes, expected_sha256)
    app = None
    try:
        with _locked() as (folder, guard):
            setup, proposed, _ = _prepared(folder, original_setup_bytes, expected_sha256)
            _require(os.path.lexists(folder / 'installed.json'))
            installed = _committed(folder, setup, proposed, expected_sha256)
            intent = dict(format='native-install-open/1', setup_sha256=expected_sha256,
                          store_id=installed['store_id'], bootstrap_id=BOOTSTRAP_ID)
            fresh = not os.path.lexists(folder / 'open-intent.json')
            if fresh:
                _require(not any((BASE / 'console-inputs').iterdir()))
                _save(folder / 'open-intent.json', canonical(intent))
            else:
                _require(_json(folder / 'open-intent.json') == intent)
            guard()
            app = NativeConsoleApp(root=BASE / 'project', project_id=PROJECT_ID,
                actor=setup['actor'], bootstrap_id=BOOTSTRAP_ID, artifact_root=BASE / 'console-inputs',
                fresh=fresh, launcher=launcher, worker=worker)
        return app
    except BaseException:
        if app is not None:
            app.close()
        raise
