"""Atomic, credential-free local controller for cooperative workers of one OS owner."""
import base64
import copy
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
import re
import uuid

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from framework.core.protocol import load_json, validate, schema_errors, overlap, within, timestamp
from framework.local.storage import authority_lock, atomic_json, check_install_journal, fingerprint, root_path, safe_path
from framework.local import lifecycle

ROOT = Path(__file__).resolve().parents[2]
LIVE = ('reserved', 'active')
UNKNOWN = ('creating', 'launching', 'running', 'unknown')
LAUNCH_PROTOCOL = 'persist-before-spawn/1'
DIRECT_WORKSPACE_PREFIX = 'v4-direct-local-'


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def find(rows, key):
    for row in rows:
        if row['id'] == key:
            return row
    raise ValueError('unknown identifier: ' + str(key))


def envelope(snapshot, store_id=None):
    snapshot = copy.deepcopy(snapshot)
    if snapshot['schema_version'] not in ('0.1', '0.2'):
        raise ValueError('unsupported import version')
    snapshot['schema_version'] = '0.2'  # Explicit import into the local-state/1 envelope.
    counters = {}
    for assignment in snapshot['assignments']:
        counters[assignment['wp_ref']] = max(counters.get(assignment['wp_ref'], 0), assignment['fencing_token'])
    return dict(format='local-state/1', store_id=store_id or uuid.uuid4().hex, revision=0,
                snapshot=snapshot, operations={}, workspaces={}, tokens=counters, deliveries={})


def shape(state):
    lifecycle.check(state)
    core = load_json(ROOT / 'schemas/protocol.schema.json')
    local = load_json(ROOT / 'schemas/local-state.schema.json')
    registry = Registry().with_resource(core['$id'], Resource.from_contents(core))
    errors = list(Draft202012Validator(local, registry=registry).iter_errors(state))
    if errors:
        raise ValueError('invalid local state: ' + errors[0].message)
    if state['snapshot']['schema_version'] != '0.2':
        raise ValueError('local authority requires explicit protocol 0.2 import')
    errors = schema_errors(state['snapshot'])
    if errors:
        raise ValueError(errors[0])
    assignments = {a['id']: a for a in state['snapshot']['assignments']}
    for key, workspace in state['workspaces'].items():
        assignment = assignments.get(workspace['assignment_id'])
        if (workspace['id'] != key or workspace['path'] != '.ai-org/workspaces/' + key or
                assignment is None or assignment['workspace_id'] != key or
                assignment['wp_ref'] != workspace['wp_id'] or assignment['base_sha'] != workspace['baseline_sha']):
            raise ValueError('workspace registry binding mismatch')
    for assignment in assignments.values():
        if state['tokens'].get(assignment['wp_ref'], 0) < assignment['fencing_token']:
            raise ValueError('fencing counter regressed')


class Store:
    def __init__(self, root):
        self.root = root_path(root)
        self.path = safe_path(self.root, '.ai-org/state.json')

    def _read(self):
        check_install_journal(self.root)
        safe_path(self.root, '.ai-org/state.json')
        if self.path.stat().st_nlink != 1:
            raise ValueError('linked authority file refused')
        state = load_json(self.path)
        shape(state)
        return state

    def inspect(self, at=None):
        with authority_lock(self.root):
            state = self._read()
        return {'state': state, 'observed_at': at or now(),
                'consistency_errors': validate(state['snapshot'], at or now())}

    def initialize(self, snapshot, actor, at=None):
        if actor not in snapshot['project']['owner_principals']:
            raise ValueError('owner controller required')
        if snapshot['project']['state_backend'] != 'local_git':
            raise ValueError('local controller cannot import another authority backend')
        state = envelope(snapshot)
        if any(a['state'] in LIVE for a in snapshot['assignments']):
            raise ValueError('cannot import live execution rights')
        errors = validate(state['snapshot'], at or now())
        if errors:
            raise ValueError('; '.join(errors))
        with authority_lock(self.root, create=True):
            check_install_journal(self.root)
            if self.path.exists():
                raise ValueError('authority already exists; explicit migration required')
            atomic_json(self.path, state)
        return state

    @staticmethod
    def _owner(state, actor):
        if actor not in state['snapshot']['project']['owner_principals']:
            raise ValueError('owner controller required')

    @staticmethod
    def _credential(state, payload, actor, at, states=LIVE):
        if type(payload['epoch']) is not int or type(payload['token']) is not int:
            raise ValueError('epoch/token must be integers')
        assignment = find(state['snapshot']['assignments'], payload['assignment_id'])
        worker = find(state['snapshot']['workers'], assignment['worker_ref'])
        if actor != worker['principal']:
            raise ValueError('worker principal mismatch')
        if (assignment['state'] not in states or payload['epoch'] != assignment['authority_epoch'] or
                payload['token'] != assignment['fencing_token'] or
                assignment['authority_epoch'] != state['snapshot']['project']['authority_epoch'] or
                timestamp(assignment['lease_expires_at']) <= timestamp(at)):
            raise ValueError('fenced or expired assignment')
        wp = find(state['snapshot']['work_packages'], assignment['wp_ref'])
        if wp['assignment_ref'] != assignment['id']:
            raise ValueError('assignment no longer owns task')
        return assignment, wp, worker

    @staticmethod
    def _unresolved(state, wp_id):
        return any(w['wp_id'] == wp_id and w['state'] in UNKNOWN for w in state['workspaces'].values())

    @staticmethod
    def _expire(state, at):
        for assignment in state['snapshot']['assignments']:
            if assignment['state'] in LIVE and timestamp(assignment['lease_expires_at']) <= timestamp(at):
                assignment['state'] = 'expired'
                wp = find(state['snapshot']['work_packages'], assignment['wp_ref'])
                if wp['assignment_ref'] == assignment['id']:
                    wp['state'] = 'paused'
                    wp['revision'] += 1
                if 'worker_runtime' in state:
                    workspace = state['workspaces'][assignment['workspace_id']]
                    if workspace['state'] != 'planned':
                        workspace['handoff_required'] = True
                    if workspace['state'] not in ('planned', 'prepared', 'finished', 'stopped'):
                        state['worker_runtime']['workers'][assignment['worker_ref']]['stop_confirmed'] = False

    def change(self, action, payload, actor, expected_revision, operation_id, at=None, fault=None):
        if action in ('register-document-task', 'authorize-document-task', 'register-native-task', 'authorize-native-task', 'register-initial-budget') and type(expected_revision) is not int:
            raise ValueError('expected_revision must be an integer')
        if not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}', operation_id):
            raise ValueError('invalid operation_id')
        observed = at or now()
        intent = fingerprint({'action': action, 'payload': payload, 'actor': actor})
        with authority_lock(self.root):
            state = self._read()
            previous = state['operations'].get(operation_id)
            if previous:
                if previous['intent'] != intent:
                    raise ValueError('operation_id reused for a different intent')
                return {'replayed': True, 'revision': state['revision'], 'operation': previous}
            if expected_revision != state['revision']:
                raise ValueError('revision conflict')
            if action in ('claim', 'dispatch-next', 'recover-prepared', 'register-document-task', 'authorize-document-task', 'register-native-task', 'authorize-native-task'):
                # _apply only changes this detached state; its stopped-workspace
                # checks can scan large trees, including never-launched recovery.
                # Keep expected_revision's strict
                # CAS semantics, including conflicts with unrelated commits.
                version = fingerprint(state)
            else:
                # Initial budget registration must inspect original execution
                # history, not expire/fence assignments as a side effect.
                if action != 'register-initial-budget':
                    self._expire(state, observed)
                result = self._apply(state, action, payload, actor, observed)
                return self._commit_change(state, result, action, actor, operation_id,
                                           intent, observed, fault)

        if action not in ('register-document-task', 'authorize-document-task', 'register-native-task', 'authorize-native-task'):
            self._expire(state, observed)
        result = self._apply(state, action, payload, actor, observed)
        with authority_lock(self.root):
            latest = self._read()
            previous = latest['operations'].get(operation_id)
            if previous:
                if previous['intent'] != intent:
                    raise ValueError('operation_id reused for a different intent')
                return {'replayed': True, 'revision': latest['revision'], 'operation': previous}
            if latest['revision'] != expected_revision or fingerprint(latest) != version:
                raise ValueError('revision conflict during file validation; reconcile before retry')
            # Real time may have advanced during file work. Never renew a lease
            # or accept a stale grant merely because the initial snapshot passed.
            committed_at = at or now()
            if action in ('authorize-document-task', 'authorize-native-task'):
                from framework.local.task_authorization import check_expiry
                check_expiry(result['expires_at'], committed_at)
            if result.get('assignment_id'):
                chosen = find(state['snapshot']['assignments'], result['assignment_id'])
                if action == 'recover-prepared':
                    wp = find(state['snapshot']['work_packages'], chosen['wp_ref'])
                    authorization = find(state['snapshot']['authorizations'], wp['authorization_ref'])
                    if (authorization['state'] != 'granted' or
                            timestamp(authorization['expires_at']) <= timestamp(committed_at)):
                        raise ValueError('authorization changed or expired during prepared recovery')
                else:
                    lifecycle.claimable(state, chosen['worker_ref'], committed_at)
            return self._commit_change(state, result, action, actor, operation_id,
                                       intent, committed_at, fault)

    def _commit_change(self, state, result, action, actor, operation_id, intent, observed, fault):
        """Commit caller-owned state while the caller holds authority_lock."""
        state['revision'] += 1
        state['snapshot']['project']['revision'] += 1
        errors = validate(state['snapshot'], observed)
        if errors:
            raise ValueError('; '.join(errors))
        receipt = {'intent': intent, 'action': action, 'actor': actor, 'at': observed,
                   'status': 'committed', 'result': result, 'revision': state['revision']}
        state['operations'][operation_id] = receipt
        shape(state)
        if fault:
            fault('before_commit')
        atomic_json(self.path, state)
        if fault:
            fault('after_commit')
        return {'replayed': False, 'revision': state['revision'], 'operation': receipt}

    def _apply(self, state, action, payload, actor, at):
        snapshot = state['snapshot']
        if action == 'register-initial-budget':
            # Trusted Owner-controller ingress only. A decision reference is
            # retained provenance, not authentication or a task/provider grant.
            # This is initial status registration, never a quota reset/top-up.
            self._owner(state, actor)
            if type(payload) is not dict or set(payload) != {'store_id', 'project_id', 'budget', 'decision_ref'}:
                raise ValueError('exact initial budget fields required')
            if any(type(payload[key]) is not str for key in payload):
                raise ValueError('initial budget fields must be strings')
            project = snapshot['project']
            decision = payload['decision_ref']
            if (payload['store_id'] != state['store_id'] or payload['project_id'] != project['id']
                    or payload['budget'] != 'available' or not decision.strip()
                    or len(decision) > 2048 or '\x00' in decision):
                raise ValueError('original Store/project and bounded Owner decision required')
            if (project['profile'] != 'lite' or project['state_backend'] != 'local_git'
                    or project['paused'] or project['budget'] != 'unknown'):
                raise ValueError('only unpaused unknown initial Lite budget may be registered')
            if (snapshot['authorizations'] or snapshot['assignments'] or snapshot['checkpoints']
                    or state['workspaces'] or state['tokens'] or state['deliveries']
                    or any(receipt.get('action') == action for receipt in state['operations'].values())
                    or any(wp['state'] != 'planned' or any(wp[key] is not None for key in
                           ('authorization_ref', 'assignment_ref', 'checkpoint_ref', 'submitted_sha'))
                           for wp in snapshot['work_packages'])):
                raise ValueError('existing authorization/execution history requires separate reconciliation')
            project['budget'] = 'available'
            return dict(store_id=state['store_id'], project_id=project['id'], previous_budget='unknown',
                        budget='available', decision_ref=decision, execution_authorized=False,
                        worker_started=False, task_grants_created=0, fees_incurred=False)
        if action in ('register-document-task', 'register-native-task'):
            from framework.local.task_registration import append_planned
            return append_planned(self.root, state, payload, actor, native=action == 'register-native-task')
        if action in ('authorize-document-task', 'authorize-native-task'):
            from framework.local.task_authorization import authorize_document
            return authorize_document(self.root, state, payload, actor, at, native=action == 'authorize-native-task')
        if action in ('claim', 'dispatch-next'):
            domain = payload.get('execution_domain', 'general')
            if type(domain) is not str or domain not in ('general', 'direct-local-only'):
                raise ValueError('unsupported execution domain')
        if action in ('enable-lifecycle', 'worker-event', 'scheduler-tick', 'dispatch-next'):
            self._owner(state, actor)
            if action == 'enable-lifecycle':
                return lifecycle.enable(state, payload, at)
            if action == 'worker-event':
                return lifecycle.observe(state, payload, at)
            if action == 'scheduler-tick':
                return lifecycle.tick(state, at)
            if 'worker_runtime' not in state:
                raise ValueError('configure worker lifecycle before automatic dispatch')
            lifecycle.tick(state, at, create_probes=False)
            rejected = []
            for wp in sorted(snapshot['work_packages'], key=lambda x: x['id']):
                for worker in sorted(snapshot['workers'], key=lambda x: x['id']):
                    trial = copy.deepcopy(state)
                    session = dict(id='session-' + uuid.uuid4().hex, worker_ref=worker['id'],
                                   host_ref=worker['host_ref'], provider_ref=worker['provider_ref'],
                                   context_ref='pending-provider-context')
                    trial['snapshot']['sessions'].append(session)
                    try:
                        result = self._apply(trial, 'claim', dict(wp_id=wp['id'], worker_id=worker['id'],
                            session_id=session['id'], lease_seconds=payload.get('lease_seconds', 300),
                            execution_domain=domain), worker['principal'], at)
                        errors = validate(trial['snapshot'], at)
                        if errors:
                            raise ValueError('; '.join(errors))
                    except ValueError as error:
                        rejected.append({'wp_id': wp['id'], 'worker_id': worker['id'], 'reason': str(error)})
                        continue
                    lifecycle.refresh(trial, worker['id'])
                    state.clear()
                    state.update(trial)
                    return dict(result, worker_id=worker['id'], wp_id=wp['id'], session_id=session['id'], model_calls=0)
            return {'assignment_id': None, 'rejected': rejected, 'model_calls': 0}
        if action == 'register-worker':
            self._owner(state, actor)
            worker = payload['worker']
            enabled = 'worker_runtime' in state
            if enabled and any(w['id'] == worker['id'] for w in snapshot['workers']):
                raise ValueError('runtime identity is immutable; replay the original operation')
            if (worker['provider_ref'] != payload['provider']['id'] or
                    worker['host_ref'] != payload['host']['id'] or
                    payload['session']['worker_ref'] != worker['id'] or
                    payload['session']['provider_ref'] != worker['provider_ref'] or
                    payload['session']['host_ref'] != worker['host_ref']):
                raise ValueError('registration identity binding mismatch')
            if any(a['worker_ref'] == worker['id'] and a['state'] in LIVE for a in snapshot['assignments']):
                raise ValueError('cannot reconfigure an assigned worker')
            for group, field in [('providers', 'provider'), ('hosts', 'host'), ('workers', 'worker'), ('sessions', 'session')]:
                row = payload[field]
                existing = [r for r in snapshot[group] if r['id'] == row['id']]
                if existing and existing[0] != row:
                    raise ValueError('registered identity is immutable; register a new identity')
                if not existing:
                    snapshot[group].append(copy.deepcopy(row))
            if enabled:
                status = lifecycle.admit(state, payload.get('runtime'), worker['id'], at)
                return {'worker_id': worker['id'], 'status': status, 'execution_started': False}
            return {'worker_id': worker['id']}
        if action == 'claim':
            wp = find(snapshot['work_packages'], payload['wp_id'])
            worker = find(snapshot['workers'], payload['worker_id'])
            lifecycle.claimable(state, worker['id'], at)
            if wp['id'] in state['deliveries']:
                raise ValueError('logical delivery already recorded; no re-execution')
            session = find(snapshot['sessions'], payload['session_id'])
            if actor != worker['principal'] or session['worker_ref'] != worker['id']:
                raise ValueError('worker/session principal mismatch')
            if wp['state'] not in ('planned', 'ready', 'paused') or wp['blocking_conditions']:
                raise ValueError('task is not claimable')
            if self._unresolved(state, wp['id']):
                raise ValueError('unknown workspace/process outcome; reconcile before reassignment')
            if wp['checkpoint_ref'] and find(snapshot['checkpoints'], wp['checkpoint_ref'])['unknown_operations']:
                raise ValueError('checkpoint has unknown operations')
            if any(a['wp_ref'] == wp['id'] and a['state'] in LIVE for a in snapshot['assignments']):
                raise ValueError('task already claimed')
            if wp['kind'] not in worker['capabilities']:
                raise ValueError('worker capability mismatch')
            if not wp['baseline_sha']:
                raise ValueError('unknown baseline')
            recovery_source = None
            if wp['assignment_ref']:
                previous = find(snapshot['assignments'], wp['assignment_ref'])
                old_workspace = state['workspaces'][previous['workspace_id']]
                if old_workspace.get('handoff_required') and not old_workspace.get('checkpoint'):
                    raise ValueError('interrupted work must be checkpointed before reassignment')
                if old_workspace.get('checkpoint'):
                    from framework.local.handoff import checked_checkpoint
                    if old_workspace['state'] != 'stopped':
                        raise ValueError('checkpoint handoff requires confirmed stopped writer')
                    checked_checkpoint(self.root, state, wp, old_workspace)
                    recovery_source = old_workspace['id']
            seconds = payload['lease_seconds']
            if type(seconds) is not int or not 1 <= seconds <= 3600:
                raise ValueError('lease_seconds must be 1..3600')
            counter = state['tokens'].get(wp['id'], 0) + 1
            state['tokens'][wp['id']] = counter
            identity = 'assignment-' + uuid.uuid4().hex
            workspace = (DIRECT_WORKSPACE_PREFIX if domain == 'direct-local-only' else 'workspace-') + uuid.uuid4().hex
            lease = (timestamp(at) + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%SZ')
            assignment = dict(id=identity, wp_ref=wp['id'], worker_ref=worker['id'], session_ref=session['id'],
                              role_ref=wp['accountable_role'], authority_epoch=snapshot['project']['authority_epoch'],
                              fencing_token=counter, workspace_id=workspace, base_sha=wp['baseline_sha'],
                              allowed_paths=copy.deepcopy(wp['allowed_paths']), state='reserved', lease_expires_at=lease,
                              heartbeat_at=at, last_checkpoint=None, revocation_reason=None)
            snapshot['assignments'].append(assignment)
            wp.update(state='ready', assignment_ref=identity, implementer=actor, checkpoint_ref=None,
                      revision=wp['revision'] + 1)
            state['workspaces'][workspace] = {'id': workspace, 'wp_id': wp['id'], 'assignment_id': identity,
                                              'path': '.ai-org/workspaces/' + workspace,
                                              'baseline_sha': wp['baseline_sha'], 'state': 'planned', 'run': None}
            if recovery_source:
                state['workspaces'][workspace]['recovery_source'] = recovery_source
            if 'worker_runtime' in state:
                lifecycle.refresh(state, worker['id'])
            return {'assignment_id': identity, 'epoch': assignment['authority_epoch'], 'token': counter,
                    'lease_expires_at': lease, 'workspace_id': workspace}
        if action == 'revoke':
            self._owner(state, actor)
            assignment = find(snapshot['assignments'], payload['assignment_id'])
            if assignment['state'] not in LIVE:
                raise ValueError('assignment is not live')
            assignment.update(state='revoked', revocation_reason=payload['reason'])
            wp = find(snapshot['work_packages'], assignment['wp_ref'])
            wp.update(state='paused', revision=wp['revision'] + 1)
            if 'worker_runtime' in state:
                workspace = state['workspaces'][assignment['workspace_id']]
                if workspace['state'] != 'planned':
                    workspace['handoff_required'] = True
                lifecycle.refresh(state, assignment['worker_ref'])
            return {'assignment_id': assignment['id'], 'state': 'revoked'}
        if action == 'reconcile':
            self._owner(state, actor)
            workspace = state['workspaces'][payload['workspace_id']]
            if workspace['state'] != 'creating' or payload['resolution'] != 'workspace-present':
                raise ValueError('only a pre-launch workspace can be reconciled automatically')
            from framework.local.runner import verify_workspace
            verify_workspace(self.root, workspace, pristine=True)
            workspace['state'] = 'prepared'
            return {'workspace_id': workspace['id'], 'state': 'prepared'}
        if action == 'recover-prepared':
            from framework.local.handoff import recover_prepared_state
            return recover_prepared_state(self.root, state, payload, actor, at)
        assignment, wp, worker = self._credential(state, payload, actor, at)
        if action in ('start', 'run-begin', 'submit'):
            lifecycle.claimable(state, worker['id'], at)
        workspace = state['workspaces'][assignment['workspace_id']]
        if action in ('run-begin', 'submit') and workspace.get('recovery_source') and not workspace.get('restored'):
            raise ValueError('handoff restoration incomplete; execution and delivery blocked')
        if action == 'heartbeat':
            seconds = payload['lease_seconds']
            if type(seconds) is not int or not 1 <= seconds <= 3600:
                raise ValueError('invalid lease duration')
            assignment['heartbeat_at'] = at
            assignment['lease_expires_at'] = (timestamp(at) + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%SZ')
            return {'lease_expires_at': assignment['lease_expires_at']}
        if action == 'release':
            if workspace['state'] in UNKNOWN:
                raise ValueError('cannot release an unresolved runner')
            assignment['state'] = 'released'
            wp.update(state='paused', revision=wp['revision'] + 1)
            if 'worker_runtime' in state:
                lifecycle.refresh(state, worker['id'])
            return {'state': 'released'}
        if action == 'start':
            if assignment['state'] != 'reserved' or workspace['state'] != 'planned':
                raise ValueError('start requires a fresh reservation')
            assignment['state'] = 'active'
            wp.update(state='in_progress', revision=wp['revision'] + 1)
            workspace['state'] = 'creating'
            # This versioned, committed receipt supports the narrow no-launch
            # recovery path. All reviewed launchers persist run-begin before
            # spawning a process or publishing an external request. Legacy
            # receipts without this proof are never retroactively upgraded.
            result = {'workspace_id': workspace['id'], 'state': 'creating'}
            if workspace['id'].startswith(DIRECT_WORKSPACE_PREFIX):
                from framework.local.handoff import binding
                result.update(launch_protocol=LAUNCH_PROTOCOL, execution_domain='direct-local-only',
                    assignment_id=assignment['id'], epoch=assignment['authority_epoch'], token=assignment['fencing_token'],
                    work_binding_sha256=binding(wp),
                    authorization_sha256=fingerprint(find(snapshot['authorizations'], wp['authorization_ref'])))
            return result
        if action == 'submit':
            if assignment['state'] != 'active' or workspace['state'] not in ('prepared', 'finished'):
                raise ValueError('workspace is not ready for controlled delivery')
            relative = payload['path']
            if not any(within(relative, p) for p in assignment['allowed_paths']) or any(
                    within(relative, p) for p in wp['forbidden_paths']):
                raise ValueError('artifact outside assigned scope')
            path = safe_path(safe_path(self.root, workspace['path']), relative)
            if not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > 65536:
                raise ValueError('artifact must be a regular single-link file of at most 64 KiB')
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest != payload['sha256']:
                raise ValueError('artifact changed')
            if wp['id'] in state['deliveries']:
                raise ValueError('delivery already exists')
            state['deliveries'][wp['id']] = {'assignment_id': assignment['id'], 'epoch': payload['epoch'],
                'token': payload['token'], 'path': relative, 'sha256': digest,
                'content_base64': base64.b64encode(data).decode(), 'baseline_sha': assignment['base_sha']}
            return {'delivery_id': wp['id'], 'sha256': digest, 'accepted': False}
        if action == 'run-begin':
            if assignment['state'] != 'active' or workspace['state'] != 'prepared' or workspace['run'] is not None:
                raise ValueError('runner already invoked or outcome unknown')
            relative = payload['path']
            safe_path(self.root, relative)
            if relative.split('/')[0] in ('.git', '.ai-org') or not any(
                    within(relative, p) for p in assignment['allowed_paths']) or any(
                    within(relative, p) for p in wp['forbidden_paths']):
                raise ValueError('synthetic output outside assigned scope')
            workspace.update(state='launching', run={'state': 'launching', 'path': relative,
                'content_sha256': payload['content_sha256'], 'started_at': at})
            if 'worker_runtime' in state:
                state['worker_runtime']['workers'][worker['id']]['stop_confirmed'] = False
            return {'workspace_id': workspace['id']}
        raise ValueError('unknown action: ' + action)

    def guard(self, credentials, actor):
        with authority_lock(self.root):
            state = self._read()
            self._credential(state, credentials, actor, now(), states=('active',))
            assignment = find(state['snapshot']['assignments'], credentials['assignment_id'])
            lifecycle.claimable(state, assignment['worker_ref'], now())
            errors = validate(state['snapshot'], now())
            if errors:
                raise ValueError('; '.join(errors))
            return state

    def workspace_phase(self, credentials, actor, expected, new, run=None, allow_fenced=False):
        """Trusted runner reconciliation only; not exposed as a caller-controlled CLI action."""
        with authority_lock(self.root):
            state = self._read()
            if allow_fenced:
                assignment = find(state['snapshot']['assignments'], credentials['assignment_id'])
                worker = find(state['snapshot']['workers'], assignment['worker_ref'])
                if (actor != worker['principal'] or credentials['token'] != assignment['fencing_token'] or
                        credentials['epoch'] != assignment['authority_epoch']):
                    raise ValueError('runner identity mismatch')
            else:
                assignment, _, _ = self._credential(state, credentials, actor, now(), states=('active',))
            workspace = state['workspaces'][assignment['workspace_id']]
            if workspace['state'] != expected:
                raise ValueError('workspace phase conflict')
            workspace['state'] = new
            if run is not None:
                workspace['run'] = run
            if 'worker_runtime' in state:
                identity = assignment['worker_ref']
                if new in ('finished', 'stopped'):
                    # Called only by the reviewed runner after its process wait/reconciliation.
                    unresolved = any(w['state'] in UNKNOWN and
                        find(state['snapshot']['assignments'], w['assignment_id'])['worker_ref'] == identity
                        for w in state['workspaces'].values())
                    state['worker_runtime']['workers'][identity]['stop_confirmed'] = not unresolved
                lifecycle.refresh(state, identity)
            state['revision'] += 1
            state['snapshot']['project']['revision'] += 1
            atomic_json(self.path, state)
            return workspace
