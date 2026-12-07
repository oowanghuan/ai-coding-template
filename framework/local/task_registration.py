"""Append a checked planned document draft; never grant or refresh execution."""
import copy
import hashlib

from framework.core.protocol import overlap
from framework.local import intake
from framework.local.runner import git
from framework.local.storage import fingerprint, safe_path


def comparable(draft):
    # A previous preview may have materialized the existing Store mutex. This
    # observation does not change the work definition or grant registration.
    if draft.get('operational_files_created') not in ([], ['.ai-org/lock']):
        raise ValueError('unsupported operational file observation')
    return {key: value for key, value in draft.items() if key != 'operational_files_created'}


def clean_baseline(root, draft):
    """Do not silently omit dirty or staged inputs from a HEAD-based workspace."""
    baseline = draft['context']['baseline_sha']
    scope = draft['context']['scope']
    paths = [item['path'] for item in scope]
    tree = {}
    for row in git(root, 'ls-tree', '-rz', '--full-tree', baseline, '--', *paths).split(b'\0'):
        if not row:
            continue
        meta, path = row.split(b'\t', 1)
        mode, kind, blob = meta.decode().split()
        tree[path.decode()] = (mode, kind, blob)
    index = {}
    for row in git(root, 'ls-files', '--stage', '-z', '--', *paths).split(b'\0'):
        if not row:
            continue
        meta, path = row.split(b'\t', 1)
        mode, blob, stage = meta.decode().split()
        if stage != '0' or path.decode() in index:
            raise ValueError('registration requires a clean Git baseline; unresolved index')
        index[path.decode()] = (mode, 'blob', blob)
    if tree != index:
        raise ValueError('registration requires a clean Git baseline; staged scope differs')
    for item in scope:
        actual = safe_path(root, item['path'])
        if any(parent.exists() and not parent.is_dir() for parent in actual.parents if parent != root):
            raise ValueError('registration scope parent changed')
        if (actual.exists() != item['exists'] or (actual.exists() and (
                not actual.is_file() or actual.stat().st_nlink != 1 or actual.stat().st_size > 1024 * 1024
                or actual.stat().st_mode & 0o777 != item['mode']
                or hashlib.sha256(actual.read_bytes()).hexdigest() != item['sha256']))):
            raise ValueError('registration scope changed during file validation')
        entry = tree.get(item['path'])
        if entry is None:
            if item['exists']:
                raise ValueError('registration requires a clean Git baseline; existing untracked input')
            continue
        mode, kind, blob = entry
        if (mode != '100644' or kind != 'blob' or not item['exists']
                or hashlib.sha256(git(root, 'cat-file', 'blob', blob)).hexdigest() != item['sha256']):
            raise ValueError('registration requires a clean Git baseline; dirty or unsupported scope')
    if git(root, 'rev-parse', '--verify', 'HEAD').decode().strip() != baseline:
        raise ValueError('registration Git baseline changed during file validation')


def append_planned(root, state, draft, actor, *, native=False):
    """Called on the detached Store snapshot, outside its shared authority lock.

    Store.change owns final revision/fingerprint CAS and the sole durable write.
    The calling controller is already trusted; an actor string is not OS identity.
    """
    snapshot = state['snapshot']
    if actor not in snapshot['project']['owner_principals']:
        raise ValueError('owner controller required')
    if snapshot['project']['paused']:
        raise ValueError('project paused; no task registration')
    if not isinstance(draft, dict) or draft.get('format') != 'lite-task-draft/1':
        raise ValueError('exact Lite task draft required')
    wp = draft.get('work_package')
    context = draft.get('context')
    if not isinstance(wp, dict) or not isinstance(context, dict):
        raise ValueError('draft definition and context required')
    if any(item['id'] == wp.get('id') for item in snapshot['work_packages']):
        raise ValueError('task identity already registered; reconcile the original operation')
    if (type(context.get('authority_revision')) is not int
            or context['authority_revision'] != state['revision']
            or context.get('authority_sha256') != fingerprint(state)
            or context.get('project_id') != snapshot['project']['id']):
        raise ValueError('draft authority context is stale or belongs to another project')
    from framework.lite.native_task import PROFILE
    profile = PROFILE if native else None
    if draft.get('task_profile') != profile: raise ValueError('task profile/action mismatch')
    current = intake.plan_document_task(root, draft.get('request'), task_profile=profile)
    if comparable(draft) != comparable(current):
        raise ValueError('draft differs from current checked request and context')
    clean_baseline(root, current)
    checkpoints = {item['id']: item for item in snapshot['checkpoints']}
    for previous in snapshot['work_packages']:
        workspaces = [w for w in state['workspaces'].values() if w['wp_id'] == previous['id']]
        unresolved = any(w['state'] in ('creating', 'launching', 'running', 'unknown')
                         or (w.get('run') or {}).get('unknown_operations') for w in workspaces)
        checkpoint = checkpoints.get(previous['checkpoint_ref'])
        unresolved = unresolved or bool(checkpoint and checkpoint['unknown_operations'])
        if unresolved and any(overlap(a, b) for a in wp['allowed_paths'] for b in previous['allowed_paths']):
            raise ValueError('unresolved scope overlaps this draft; preserve and reconcile the original task')
    # File work remains outside the shared lock. This is an observation bound to
    # a planned definition, not a seal or permission to execute these bytes.
    if comparable(intake.plan_document_task(root, draft['request'], task_profile=profile)) != comparable(current):
        raise ValueError('draft inputs changed during registration validation')
    clean_baseline(root, current)
    snapshot['work_packages'].append(copy.deepcopy(current['work_package']))
    return dict(wp_id=wp['id'], state='planned', draft_sha256=fingerprint(draft),
                baseline_sha=context['baseline_sha'], source_context_sha256=fingerprint(context),
                execution_authorized=False, worker_started=False)
