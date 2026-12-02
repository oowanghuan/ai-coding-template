"""Trusted, local-only reconciliation of an already fenced provider invocation.

This is a controller integration, not an OS observer or a model-facing command.
The explicitly supplied observer must read durable evidence from a reviewed
execution domain: permanently sealed against new writers, every writer stopped,
and no external effects. Main-process exit, a PID scan, a timeout or provider
stdout cannot establish those facts. No default observer or native admission.
"""
import copy
import re

from framework.local import handoff, lifecycle
from framework.local.storage import authority_lock, fingerprint, safe_path, workspace_work_lock
from framework.local.store import UNKNOWN, find
from framework.recovery.checkpoint import load_snapshot
from .invocation import TERMINAL
from .preservation import _targets, _version, unknown_invocation
from .runspec import ID
from .store_binding import StoreBinding


def _preservation_receipt(state, targets, record):
    """Select one original committed preservation, never just current pointers."""
    assignment, _, _, workspace = targets
    receipts = workspace['run'].get('preservations')
    if not isinstance(receipts, dict): raise ValueError('original preservation receipt required')
    matches = []
    for operation_id, saved in receipts.items():
        if (not isinstance(operation_id, str) or not ID.fullmatch(operation_id) or
                not isinstance(saved, dict) or set(saved) != {'intent', 'result'}):
            raise ValueError('invalid preservation receipt')
        expected = dict(format='provider-preservation/1', selection=record['selection'],
            invocation_id=record['invocation_id'], operation_id=operation_id,
            checkpoint_id=assignment['last_checkpoint'], **workspace['checkpoint'],
            provisional=True, writer_stop_confirmed=False, recovery_ready=False, engineering_accepted=False)
        if saved['result'] == expected:
            matches.append(dict(operation_id=operation_id, **copy.deepcopy(saved)))
    if len(matches) != 1: raise ValueError('current checkpoint lacks a unique original preservation receipt')
    selected = matches[0]
    commits = [entry for entry in state['operations'].values()
               if entry['action'] == 'provider-checkpoint' and entry['result'] == selected['result']]
    if (len(commits) != 1 or commits[0]['status'] != 'committed' or
            commits[0]['actor'] != 'trusted-local-supervisor' or
            commits[0]['intent'] != fingerprint(selected['result'])):
        raise ValueError('original preservation commit does not match receipt')
    return selected


class RecoveryController:
    """Construct only in trusted application wiring, never from project JSON.

    observer(request) is read-only and returns the same content-bound durable
    observation on every read. It must verify the exact registered invocation
    and execution domain, including descendants and future write exclusion.
    Missing evidence raises or returns an unresolved observation; either denies
    recovery. It is deliberately separate from ordinary execution admission.
    This first path excludes declared external effects and any other unknown
    operation; those need their own idempotent effect-specific reconciliation.
    """
    def __init__(self, executor, *, observer):
        if not isinstance(executor.reservations, StoreBinding) or not callable(observer):
            raise ValueError('Store-bound executor and explicit trusted recovery observer required')
        self.executor = executor
        self.bridge = executor.reservations
        self.observer = observer

    def _observe(self, request):
        observation = self.observer(copy.deepcopy(request))
        fields = {'format', 'request_sha256', 'writers', 'external_effects', 'evidence_ref', 'evidence_sha256'}
        if (not isinstance(observation, dict) or set(observation) != fields or
                observation['format'] != 'provider-recovery-observation/1' or
                observation['request_sha256'] != fingerprint(request) or
                observation['writers'] != 'sealed_and_stopped' or
                observation['external_effects'] != 'confirmed_absent' or
                not isinstance(observation['evidence_ref'], str) or
                not observation['evidence_ref'].strip() or len(observation['evidence_ref'].encode()) > 4096 or
                not isinstance(observation['evidence_sha256'], str) or
                re.fullmatch('[0-9a-f]{64}', observation['evidence_sha256']) is None):
            raise ValueError('unresolved or misbound recovery observation')
        return copy.deepcopy(observation)

    def reconcile(self, *, invocation_id, operation_id):
        if any(not isinstance(x, str) or not ID.fullmatch(x) for x in (invocation_id, operation_id)):
            raise ValueError('bounded invocation and operation identity required')
        bridge = self.bridge
        intent = fingerprint(dict(invocation_id=invocation_id, operation_id=operation_id,
            store_id=bridge.store_id, authority=bridge.authority, selection=bridge.selection,
            binding_sha256=self.executor.binding, contract_sha256=bridge.contract))
        with workspace_work_lock(bridge.store.root, bridge.authority['workspace_id']):
            with authority_lock(bridge.store.root):
                state = bridge.store._read()
                if state['store_id'] != bridge.store_id: raise ValueError('Store identity changed')
                workspace = state['workspaces'].get(bridge.authority['workspace_id'], {})
                saved = (workspace.get('run') or {}).get('reconciliation')
                if saved is not None:
                    if saved['intent'] != intent: raise ValueError('replay original reconciliation operation')
                    result = copy.deepcopy(saved['result'])
                else:
                    result = None
            if result is not None:
                # Historical receipt only, including after higher-fence takeover.
                # Verify the pinned artifact; never grant current execution rights.
                load_snapshot(safe_path(bridge.store.root, result['path']), result['manifest_sha256'])
                return result

            record = self.executor.status(invocation_id=invocation_id)
            if record['state'] not in TERMINAL: raise ValueError('terminal invocation required')
            with authority_lock(bridge.store.root):
                state = bridge.store._read()
                targets = _targets(state, bridge, record)
                assignment, worker, wp, workspace = targets
                run = workspace['run']
                if (assignment['state'] not in ('revoked', 'expired') or wp['state'] != 'paused' or
                        not workspace.get('handoff_required') or not run.get('preservations') or
                        not workspace.get('checkpoint') or not assignment['last_checkpoint'] or
                        wp['checkpoint_ref'] != assignment['last_checkpoint']):
                    raise ValueError('preserve and fence the original invocation before reconciliation')
                if wp['external_effects'] or run.get('unknown_operations') != [unknown_invocation(record)]:
                    raise ValueError('external effects or other unknown operations require dedicated reconciliation')
                preservation = _preservation_receipt(state, targets, record)
                version = _version(state, targets)
                request = dict(format='provider-recovery-request/1', store_id=bridge.store_id,
                    authority=copy.deepcopy(bridge.authority), selection=copy.deepcopy(bridge.selection),
                    invocation_id=invocation_id, binding_sha256=record['binding_sha256'],
                    intent_sha256=record['intent_sha256'], contract_sha256=bridge.contract,
                    preservation_operation_id=preservation['operation_id'],
                    preservation_receipt_sha256=fingerprint(preservation),
                    checkpoint_id=assignment['last_checkpoint'], checkpoint=copy.deepcopy(workspace['checkpoint']),
                    unknown_operations=copy.deepcopy(run['unknown_operations']))

            if record['stdout_sha256'] is not None or record['stderr_sha256'] is not None:
                self.executor.result(invocation_id=invocation_id)
            prior = load_snapshot(safe_path(bridge.store.root, workspace['checkpoint']['path']),
                                  workspace['checkpoint']['manifest_sha256'])
            expected_context = dict(wp_ref=wp['id'], assignment_ref=assignment['id'],
                authority_epoch=assignment['authority_epoch'], fencing_token=assignment['fencing_token'],
                baseline_sha=assignment['base_sha'], binding=bridge.contract,
                unknown_operations=request['unknown_operations'])
            if (any(prior['context'].get(k) != v for k, v in expected_context.items()) or
                    workspace['checkpoint']['binding'] != bridge.contract or
                    workspace['checkpoint']['unknown_digest'] != fingerprint(request['unknown_operations'])):
                raise ValueError('preserved checkpoint does not bind original unknown invocation')
            preserved_intent = fingerprint(dict(invocation_id=invocation_id,
                binding_sha256=record['binding_sha256'], intent_sha256=record['intent_sha256'],
                completed=prior['context']['completed'], remaining=prior['context']['remaining'],
                evidence_refs=prior['context'].get('evidence_refs', [])))
            if preservation['intent'] != preserved_intent:
                raise ValueError('preservation narrative does not match original operation intent')
            observation = self._observe(request)
            # Only detached state changes until the final comparison and commit.
            # Preserve the original unknown history and observation in one receipt.
            workspace['state'] = 'stopped'
            run.update(state='stopped', writer_stop_confirmed=True, unknown_operations=[])
            receipt = handoff.capture_checkpoint_state(bridge.store, state, bridge.authority, bridge.actor,
                completed=prior['context']['completed'], remaining=prior['context']['remaining'],
                evidence_refs=[*prior['context'].get('evidence_refs', []),
                               'trusted-reconciliation-sha256:' + fingerprint(observation)])
            if self._observe(request) != observation:
                raise ValueError('recovery observation changed during file work')
            manifest = load_snapshot(safe_path(bridge.store.root, receipt['path']), receipt['manifest_sha256'])
            handoff.check_workspace_snapshot(bridge.store.root, workspace, manifest)
            result = dict(format='provider-reconciliation/1', operation_id=operation_id,
                invocation_id=invocation_id, selection=copy.deepcopy(bridge.selection), **receipt,
                observation=observation, original_request=request, writer_stop_confirmed=True,
                recovery_ready=True, execution_authorized=False, engineering_accepted=False)
            run['reconciliation'] = dict(intent=intent, result=copy.deepcopy(result))
            with authority_lock(bridge.store.root):
                latest = bridge.store._read()
                current = _targets(latest, bridge, record)
                if _version(latest, current) != version:
                    raise ValueError('reconciliation state changed during file work; reconcile before retry')
                if _preservation_receipt(latest, current, record) != preservation:
                    raise ValueError('original preservation receipt changed during file work')
                for index in (0, 2, 3):
                    current[index].clear(); current[index].update(copy.deepcopy(targets[index]))
                if 'worker_runtime' in latest:
                    others = any(w['state'] in UNKNOWN and
                        find(latest['snapshot']['assignments'], w['assignment_id'])['worker_ref'] == worker['id']
                        for w in latest['workspaces'].values())
                    latest['worker_runtime']['workers'][worker['id']]['stop_confirmed'] = not others
                    lifecycle.refresh(latest, worker['id'])
                latest['snapshot']['checkpoints'].append(copy.deepcopy(
                    find(state['snapshot']['checkpoints'], receipt['checkpoint_id'])))
                return handoff.commit(bridge.store, latest, 'provider-reconcile', result)
