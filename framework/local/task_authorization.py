"""Bounded document grants from an already trusted Owner controller.

The actor and decision reference are supplied by that controller, not proof of
OS identity or an authenticated external approval. No candidate execution here.
"""
import copy
from datetime import timedelta
import hashlib

from framework.core.protocol import load_json, overlap, timestamp
from framework.local.storage import fingerprint, safe_path
from framework.local.task_registration import clean_baseline

FIELDS = {'registration_operation_id', 'draft', 'work_package_sha256',
          'work_package_revision', 'decision_ref', 'expires_at',
          'environment_refs', 'confirmed_risk'}
INITIAL_BLOCKER = 'Risk classification and execution authorization have not been confirmed'


def check_expiry(expiry, at):
    try:
        remaining = timestamp(expiry) - timestamp(at)
    except (TypeError, ValueError):
        raise ValueError('explicit valid authorization expiry required') from None
    if not timedelta(0) < remaining <= timedelta(hours=24):
        raise ValueError('authorization expired or exceeds the bounded 24-hour grant')


def check_sources(root, draft):
    """File observations only, outside Store's shared lock; never a seal."""
    context = draft['context']
    journal = load_json(safe_path(root, '.ai-org/install-journal.json'))
    reference = context['guide']
    if journal.get('state') != 'committed' or journal.get('guide') != reference['path']:
        raise ValueError('registered installation changed or is unresolved')
    guide = safe_path(root, reference['path'])
    if (not guide.is_file() or guide.stat().st_nlink != 1 or guide.stat().st_size > 1024 * 1024
            or hashlib.sha256(guide.read_bytes()).hexdigest() != reference['sha256']):
        raise ValueError('registered guide changed')
    clean_baseline(root, draft)
    if load_json(safe_path(root, '.ai-org/install-journal.json')) != journal:
        raise ValueError('installation changed during authorization validation')
    return fingerprint(journal)


def authorize_document(root, state, request, actor, at, *, native=False):
    snapshot = state['snapshot']
    project = snapshot['project']
    if actor not in project['owner_principals']:
        raise ValueError('owner controller required')
    if project['profile'] != 'lite' or project['paused'] or project['budget'] != 'available':
        raise ValueError('Lite project must be unpaused with explicitly available budget')
    if not isinstance(request, dict) or set(request) != FIELDS:
        raise ValueError('exact document authorization fields required')
    decision = request['decision_ref']
    if not isinstance(decision, str) or not decision.strip() or len(decision) > 2048 or '\x00' in decision:
        raise ValueError('explicit bounded Owner decision reference required')
    check_expiry(request['expires_at'], at)
    if request['confirmed_risk'] != 'medium' or type(request['work_package_revision']) is not int:
        raise ValueError('this slice confirms medium risk and an exact integer WP revision')
    hosts = request['environment_refs']
    if (not isinstance(hosts, list) or not hosts or any(not isinstance(h, str) for h in hosts)
            or len(set(hosts)) != len(hosts) or hosts != sorted(hosts)
            or not set(hosts) <= {h['id'] for h in snapshot['hosts']}):
        raise ValueError('sorted unique already registered environments required')
    registration_id = request['registration_operation_id']
    if not isinstance(registration_id, str):
        raise ValueError('original registration operation required')
    registration_action = 'register-native-task' if native else 'register-document-task'
    original = state['operations'].get(registration_id)
    draft = request['draft']
    if not isinstance(draft, dict) or draft.get('format') != 'lite-task-draft/1':
        raise ValueError('original complete registered document draft required')
    if (not original or original.get('action') != registration_action
            or original.get('status') != 'committed'
            or original.get('actor') not in project['owner_principals']
            or original.get('intent') != fingerprint(dict(action=registration_action, payload=draft, actor=original['actor']))):
        raise ValueError('original trusted registration receipt does not bind this draft')
    wp = next((w for w in snapshot['work_packages'] if w['id'] == draft['work_package']['id']), None)
    if (wp is None or wp != draft['work_package'] or fingerprint(wp) != request['work_package_sha256']
            or wp['revision'] != request['work_package_revision']):
        raise ValueError('current complete initial WP differs from the confirmed registration')
    expected_receipt = dict(wp_id=wp['id'], state='planned', draft_sha256=fingerprint(draft),
        baseline_sha=draft['context']['baseline_sha'], source_context_sha256=fingerprint(draft['context']),
        execution_authorized=False, worker_started=False)
    if original['result'] != expected_receipt:
        raise ValueError('original registration result differs')
    from framework.lite.native_task import PROFILE, checked
    if draft.get('task_profile') != (PROFILE if native else None): raise ValueError('task profile/action mismatch')
    if native: checked(draft['request'])
    if (wp['kind'] != ('code' if native else 'spec') or wp['risk'] != 'medium' or wp['state'] != 'planned'
            or wp['blocking_conditions'] != [INITIAL_BLOCKER] or wp['external_effects']
            or any(wp[f] is not None for f in ('authorization_ref', 'assignment_ref', 'checkpoint_ref',
                                             'submitted_sha', 'implementer', 'reviewer', 'acceptor', 'merger'))
            or wp['id'] in state['deliveries']):
        raise ValueError('only the unchanged unstarted document registration may be authorized')
    if any(a['wp_ref'] == wp['id'] for a in snapshot['assignments']):
        raise ValueError('existing task execution history cannot be reauthorized by this entry')
    checkpoints = {c['id']: c for c in snapshot['checkpoints']}
    for other in snapshot['work_packages']:
        workspaces = [w for w in state['workspaces'].values() if w['wp_id'] == other['id']]
        unresolved = any(w['state'] in ('creating', 'launching', 'running', 'unknown')
                         or (w.get('run') or {}).get('unknown_operations') for w in workspaces)
        checkpoint = checkpoints.get(other['checkpoint_ref'])
        unresolved = unresolved or bool(checkpoint and checkpoint['unknown_operations'])
        if unresolved and any(overlap(a, b) for a in wp['allowed_paths'] for b in other['allowed_paths']):
            raise ValueError('unresolved scope overlaps this document; reconcile the existing work')
    source_observation = check_sources(root, draft)
    # A second independent observation catches changes during the first pass.
    if check_sources(root, draft) != source_observation:
        raise ValueError('installation changed between authorization observations')
    grant = dict(id=('auth-native-' if native else 'auth-document-') + fingerprint(dict(request=request, issuer=actor))[:24],
                 issuer=actor, decision_ref=decision, wp_refs=[wp['id']], role_refs=[wp['accountable_role']],
                 environment_refs=copy.deepcopy(hosts), allowed_paths=copy.deepcopy(wp['allowed_paths']),
                 external_effects=[], state='granted', expires_at=request['expires_at'])
    if any(a['id'] == grant['id'] or wp['id'] in a['wp_refs'] for a in snapshot['authorizations']):
        raise ValueError('task already has an authorization; reconcile existing authority')
    snapshot['authorizations'].append(grant)
    wp.update(authorization_ref=grant['id'], blocking_conditions=[], revision=wp['revision'] + 1)
    return dict(wp_id=wp['id'], authorization_ref=grant['id'], expires_at=grant['expires_at'],
                state='planned', confirmed_risk='medium', decision_ref=decision,
                registration_operation_id=registration_id, worker_started=False,
                current_execution_admission='not_checked', project_budget_changed=False)
