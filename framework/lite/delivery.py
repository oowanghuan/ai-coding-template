"""Capture a document delivery for the existing independent quality collector.

This is a cooperative Store observation, not an OS execution seal, a signature,
or acceptance. The collector must freeze the returned bytes and binding in its
own trusted capsule and use an independently specified acceptance oracle.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

from framework.core.protocol import timestamp, within
from framework.local.storage import fingerprint, safe_path
from framework.local.store import Store, find, now


def digest(data):
    return hashlib.sha256(data).hexdigest()


def regular(path, limit):
    """Read through no-follow descriptors; reject links and edits during reads."""
    path = Path(path)
    if not path.is_absolute() or '..' in path.parts:
        raise ValueError('absolute nontraversing input required')
    access = 0x40000000 if sys.platform == 'darwin' else getattr(os, 'O_PATH', os.O_RDONLY)
    fd = os.open('/', access | os.O_DIRECTORY)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, access | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        leaf = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            before = os.fstat(leaf)
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
                raise ValueError('bounded single-link regular file required')
            with os.fdopen(os.dup(leaf), 'rb') as stream:
                data = stream.read(limit + 1)
            after = os.fstat(leaf)
            identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink,
                                  s.st_size, s.st_mtime_ns, s.st_ctime_ns)
            if len(data) > limit or len(data) != before.st_size or identity(before) != identity(after):
                raise ValueError('file changed during capture')
            return data
        finally:
            os.close(leaf)
    finally:
        os.close(fd)


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    def nonfinite(value):
        raise ValueError('nonfinite JSON number')
    return json.loads(data, object_pairs_hook=pairs, parse_constant=nonfinite)


def receipt(state, request, action):
    if not isinstance(request, dict) or set(request) != {'operation_id', 'payload'}:
        raise ValueError('original operation ID and exact payload required')
    row = state['operations'].get(request['operation_id'])
    if (not row or row['status'] != 'committed' or row['action'] != action
            or row['intent'] != fingerprint(dict(action=action, payload=request['payload'], actor=row['actor']))):
        raise ValueError('original receipt intent mismatch: ' + action)
    return row


def check_binding(state, request, at):
    """Bind original requests to receipts and the current definition and grant."""
    if not isinstance(request, dict) or set(request) != {'registration', 'authorization', 'submission'}:
        raise ValueError('registration, authorization and submission requests required')
    registered = receipt(state, request['registration'], 'register-document-task')
    authorized = receipt(state, request['authorization'], 'authorize-document-task')
    submitted = receipt(state, request['submission'], 'submit')
    if not registered['revision'] < authorized['revision'] < submitted['revision'] <= state['revision']:
        raise ValueError('receipt order mismatch')
    draft = request['registration']['payload']
    grant_request = request['authorization']['payload']
    original = draft['work_package']
    snapshot = state['snapshot']
    wp = find(snapshot['work_packages'], original['id'])
    project = snapshot['project']
    if (registered['actor'] not in project['owner_principals'] or authorized['actor'] not in project['owner_principals']
            or project['profile'] != 'lite' or project['paused'] or project['budget'] != 'available'
            or grant_request['registration_operation_id'] != request['registration']['operation_id']
            or grant_request['draft'] != draft or grant_request['work_package_sha256'] != fingerprint(original)
            or grant_request['work_package_revision'] != original['revision']):
        raise ValueError('registration/authorization provenance changed')
    expected_registration = dict(wp_id=wp['id'], state='planned', draft_sha256=fingerprint(draft),
        baseline_sha=draft['context']['baseline_sha'], source_context_sha256=fingerprint(draft['context']),
        execution_authorized=False, worker_started=False)
    if registered['result'] != expected_registration:
        raise ValueError('registration result mismatch')
    grant_id = 'auth-document-' + fingerprint(dict(request=grant_request, issuer=authorized['actor']))[:24]
    grant = find(snapshot['authorizations'], grant_id)
    expected_grant = dict(id=grant_id, issuer=authorized['actor'], decision_ref=grant_request['decision_ref'],
        wp_refs=[wp['id']], role_refs=[wp['accountable_role']], environment_refs=grant_request['environment_refs'],
        allowed_paths=original['allowed_paths'], external_effects=[], state='granted', expires_at=grant_request['expires_at'])
    expected_authorization = dict(wp_id=wp['id'], authorization_ref=grant_id, expires_at=grant['expires_at'],
        state='planned', confirmed_risk='medium', decision_ref=grant_request['decision_ref'],
        registration_operation_id=request['registration']['operation_id'], worker_started=False,
        current_execution_admission='not_checked', project_budget_changed=False)
    if (grant != expected_grant or authorized['result'] != expected_authorization
            or wp['authorization_ref'] != grant_id or timestamp(grant['expires_at']) <= timestamp(at)):
        raise ValueError('current document grant differs or expired')
    mutable = {'state', 'revision', 'authorization_ref', 'assignment_ref', 'implementer', 'blocking_conditions'}
    if (any(wp[key] != value for key, value in original.items() if key not in mutable)
            or wp['kind'] != 'spec' or wp['blocking_conditions'] or wp['state'] != 'paused'):
        raise ValueError('document definition changed or task is not released')
    delivery = state['deliveries'][wp['id']]
    assignment = find(snapshot['assignments'], delivery['assignment_id'])
    worker = find(snapshot['workers'], assignment['worker_ref'])
    workspace = state['workspaces'][assignment['workspace_id']]
    run = workspace.get('run') or {}
    payload = request['submission']['payload']
    if (assignment['state'] != 'released' or wp['assignment_ref'] != assignment['id']
            or wp['implementer'] != worker['principal'] or submitted['actor'] != worker['principal']
            or assignment['wp_ref'] != wp['id'] or assignment['base_sha'] != wp['baseline_sha']
            or delivery['baseline_sha'] != wp['baseline_sha'] or assignment['allowed_paths'] != wp['allowed_paths']
            or assignment['authority_epoch'] != project['authority_epoch']
            or delivery['epoch'] != assignment['authority_epoch'] or delivery['token'] != assignment['fencing_token']
            or state['tokens'][wp['id']] != delivery['token'] or worker['host_ref'] not in grant['environment_refs']
            or any(payload[key] != delivery[key] for key in ('assignment_id', 'epoch', 'token', 'path', 'sha256'))
            or workspace['state'] != 'finished' or run.get('state') != 'finished'
            or type(run.get('exit_code')) is not int or run['exit_code'] != 0
            or type(run.get('pid')) is not int or run['pid'] <= 0
            or run.get('path') != delivery['path'] or run.get('content_sha256') != delivery['sha256']
            or run.get('unknown_operations') or run.get('backend') not in (
                None, 'fixed-synthetic-demo', 'linux-fixed-synthetic-demo')):
        raise ValueError('released synthetic assignment/workspace/submission binding mismatch')
    if (not any(within(delivery['path'], path) for path in assignment['allowed_paths'])
            or any(within(delivery['path'], path) for path in wp['forbidden_paths'])):
        raise ValueError('delivery outside document scope')
    submissions = [row for row in state['operations'].values() if row['action'] == 'submit'
                   and row['status'] == 'committed' and row['result'].get('delivery_id') == wp['id']]
    if len(submissions) != 1 or submitted['result'] != dict(delivery_id=wp['id'], sha256=delivery['sha256'], accepted=False):
        raise ValueError('submission receipt ambiguous or result mismatch')
    if any(w['wp_id'] == wp['id'] and (w['state'] in ('creating', 'launching', 'running', 'unknown')
           or (w.get('run') or {}).get('unknown_operations')) for w in state['workspaces'].values()):
        raise ValueError('unresolved execution remains')
    return wp, assignment, workspace, delivery, submitted


def extract_document_delivery(root, request):
    """Return the existing collector's delivery_bytes/binding capture contract.

    Original CLI request payloads are supplied by the caller, not persisted in a
    second authority store. Receipt hashes prove their identity, not the caller's
    OS identity. Current writers must already be reconciled by their controller.
    """
    store = Store(root)
    observed = store.inspect()
    if observed['consistency_errors']:
        raise ValueError('inconsistent current authority')
    state = observed['state']
    raw = regular(store.path, 4 * 1024 * 1024)
    if strict_json(raw) != state:
        raise ValueError('authority changed before capture')
    wp, assignment, workspace, delivery, submitted = check_binding(state, request, now())
    data = base64.b64decode(delivery['content_base64'], validate=True)
    if len(data) > 65536 or digest(data) != delivery['sha256']:
        raise ValueError('captured delivery hash mismatch')
    artifact = safe_path(safe_path(store.root, workspace['path']), delivery['path'])
    if regular(artifact, 65536) != data or regular(artifact, 65536) != data:
        raise ValueError('workspace artifact changed or differs from submission')
    final = store.inspect()
    if final['consistency_errors'] or final['state'] != state or regular(store.path, 4 * 1024 * 1024) != raw:
        raise ValueError('authority changed during capture')
    check_binding(final['state'], request, now())  # Including expiry at return.
    if regular(artifact, 65536) != data or regular(store.path, 4 * 1024 * 1024) != raw:
        raise ValueError('delivery changed during final capture check')
    binding = dict(format='worker-delivery-binding/1', wp_id=wp['id'], wp_revision=wp['revision'],
        assignment_id=assignment['id'], worker_id=assignment['worker_ref'], workspace_id=workspace['id'],
        epoch=delivery['epoch'], token=delivery['token'], path=delivery['path'], artifact_sha256=digest(data),
        baseline_sha=delivery['baseline_sha'], authority_sha256=digest(raw),
        submit_operation_id=request['submission']['operation_id'], submit_revision=submitted['revision'],
        provenance='synthetic_fixture', scope='document-artifact')
    return dict(delivery_bytes=data, binding=binding, authority_sha256=digest(raw))
