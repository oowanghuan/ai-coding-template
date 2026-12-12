"""Fixed Linux synthetic worker in an independently admitted, credentialless domain.

This function does not create or attest that outer domain. It is never selected
as a fallback for the Darwin runner and cannot run CLI/provider/user commands.
The owned group check below covers only this pinned, non-forking helper; it is
not an all-writers-stopped assertion for arbitrary native execution domains.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time

from framework.core.protocol import within
from framework.local.runner import verify_workspace
from framework.local.storage import safe_path
from framework.local.store import DIRECT_WORKSPACE_PREFIX, Store, find

BACKEND = 'linux-fixed-synthetic-demo'
WORKER_SHA256 = '05188893d5f9d87f3bd9d7c44e3e82be8c7c53293d538c02742fd8204dfee97d'


def _worker():
    path = Path(__file__).with_name('worker_process.py').absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('fixed worker source cannot be linked')
    info = path.stat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 4096
            or hashlib.sha256(path.read_bytes()).hexdigest() != WORKER_SHA256):
        raise ValueError('fixed worker source binding mismatch')
    return path


def _general(workspace):
    if any(part.casefold().startswith(DIRECT_WORKSPACE_PREFIX.casefold())
           for value in (workspace['id'], workspace['path']) for part in value.split('/')):
        raise ValueError('direct-local namespace is not supported by this runner')


def _group_absent(process):
    try:
        os.killpg(process.pid, 0)
    except ProcessLookupError:
        return True
    return False


def _stop(process):
    """One bounded cleanup, only the group of this owned start_new_session child."""
    if process is None:
        return False  # Popen may have failed after an unobserved spawn.
    try:
        if process.poll() is None or not _group_absent(process):
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            if process.poll() is None or not _group_absent(process):
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=2)
        process.wait(timeout=0)
        return _group_absent(process)
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        if process.stdin is not None:
            try:
                process.stdin.close()
            except OSError:
                pass


def run(root, credentials, actor, path, content, operation_id, expected_revision,
        delay_seconds=0, timeout=20, fault=None):
    """Run only the fixed file-writing fixture; submit/release remain separate.

    The trusted caller must supply the reviewed outer isolation. Linux detection
    and a matching helper hash are necessary input checks, not admission proof.
    Exceptions never create a new operation or retry an unresolved original one.
    """
    if sys.platform != 'linux':
        raise ValueError('Linux fixed fixture unavailable; execution refused')
    if (not isinstance(content, str) or len(content.encode('utf-8')) > 65536
            or any(type(x) not in (int, float) or not math.isfinite(x)
                   for x in (delay_seconds, timeout))
            or not 0 <= delay_seconds <= 30 or not 0 < timeout <= 60):
        raise ValueError('bounded synthetic task only')
    helper = _worker()
    store = Store(root)
    before = store.inspect()['state']
    assignment = find(before['snapshot']['assignments'], credentials['assignment_id'])
    _general(before['workspaces'][assignment['workspace_id']])
    content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()
    payload = dict(credentials, path=path, content_sha256=content_hash,
                   delay_seconds=delay_seconds, timeout=timeout)
    result = store.change('run-begin', payload, actor, expected_revision, operation_id)
    state = store.inspect()['state']
    assignment = find(state['snapshot']['assignments'], credentials['assignment_id'])
    workspace = state['workspaces'][assignment['workspace_id']]
    if result['replayed']:
        recorded = workspace['run'] or {}
        if (workspace['state'] == recorded.get('state') == 'finished'
                and recorded.get('backend') == BACKEND
                and recorded.get('operation_id') == operation_id
                and recorded.get('exit_code') == 0 and recorded.get('unknown_operations') == []
                and recorded.get('path') == path and recorded.get('content_sha256') == content_hash):
            return recorded
        raise ValueError('runner outcome unresolved or stopped; do not repeat')
    marker = dict(workspace['run'], operation_id=operation_id, backend=BACKEND,
                  unknown_operations=[operation_id])
    process = None
    try:
        _general(workspace)
        if fault:
            fault('launch_intent_saved')
        store.guard(credentials, actor)
        directory = verify_workspace(store.root, workspace)
        target = safe_path(directory, path)
        wp = find(state['snapshot']['work_packages'], assignment['wp_ref'])
        if (path.split('/')[0] in ('.git', '.ai-org')
                or not any(within(path, p) for p in assignment['allowed_paths'])
                or any(within(path, p) for p in wp['forbidden_paths'])):
            raise ValueError('synthetic output outside assigned scope')
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and (not target.is_file() or target.stat().st_nlink != 1):
            raise ValueError('linked/non-file output refused')
        scratch = safe_path(store.root, '.ai-org/runner/' + assignment['workspace_id'])
        scratch.mkdir(parents=True, mode=0o700, exist_ok=False)
        stdout, stderr = scratch / 'stdout.log', scratch / 'stderr.log'
        env = {'HOME': str(scratch), 'TMPDIR': str(scratch), 'PATH': '/usr/bin:/bin',
               'PYTHONNOUSERSITE': '1', 'PYTHONDONTWRITEBYTECODE': '1', 'LANG': 'C.UTF-8'}
        # Whole communication has one deadline, including stdin; no blocking write
        # before timeout supervision. No inherited host environment or descriptors.
        job = json.dumps({'path': path, 'content': content, 'delay_seconds': delay_seconds}).encode()
        deadline = time.monotonic() + timeout
        with stdout.open('xb') as out, stderr.open('xb') as err:
            process = subprocess.Popen(['/usr/bin/python3', '-I', '-B', '-S', str(helper)],
                cwd=directory, env=env, stdin=subprocess.PIPE, stdout=out, stderr=err,
                start_new_session=True, close_fds=True)
            marker.update(state='running', pid=process.pid, process_group=process.pid)
            if fault:
                fault('process_started')
            store.workspace_phase(credentials, actor, 'launching', 'running', run=marker)
            first = True
            while True:
                store.guard(credentials, actor)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ValueError('synthetic runner timeout')
                try:
                    process.communicate(input=job if first else None, timeout=min(0.05, remaining))
                    break
                except subprocess.TimeoutExpired:
                    first = False
            process.wait(timeout=0)
            if not _group_absent(process):
                raise ValueError('owned fixed worker group remains; reconcile')
            if fault:
                fault('process_exited')
            store.guard(credentials, actor)
            if process.returncode != 0:
                raise ValueError('synthetic process failed; inspect preserved logs')
            if (not target.is_file() or target.is_symlink() or target.stat().st_nlink != 1
                    or target.read_bytes() != content.encode('utf-8')):
                raise ValueError('synthetic output content mismatch')
            marker.update(state='finished', exit_code=process.returncode, unknown_operations=[],
                          stdout_sha256=hashlib.sha256(stdout.read_bytes()).hexdigest(),
                          stderr_sha256=hashlib.sha256(stderr.read_bytes()).hexdigest())
            store.workspace_phase(credentials, actor, 'running', 'finished', run=marker)
    except BaseException:
        stopped = _stop(process)
        current = store.inspect()['state']['workspaces'][assignment['workspace_id']]
        if current['state'] in ('launching', 'running', 'unknown'):
            phase = 'stopped' if stopped else 'unknown'
            marker.update(state=phase, exit_code=process.returncode if process else None,
                          unknown_operations=[] if stopped else [operation_id])
            store.workspace_phase(credentials, actor, current['state'], phase, run=marker, allow_fenced=True)
        raise
    return marker
