"""Trusted invocation-to-checkpoint preservation; never grants writer handoff."""
import copy

from framework.local import handoff, lifecycle
from framework.local.storage import authority_lock, fingerprint, safe_path
from framework.local.store import find
from framework.recovery.checkpoint import load_snapshot
from .runspec import ID
from .store_binding import StoreBinding


def _targets(state, bridge, record):
    assignment, worker, wp, workspace = handoff.assigned(state, bridge.authority, bridge.actor)
    if (state['store_id'] != bridge.store_id or workspace['id'] != bridge.authority['workspace_id'] or
            handoff.binding(wp) != bridge.contract):
        raise ValueError('preservation authority/contract changed; reconcile first')
    run = workspace['run'] or {}
    if (run.get('format') != 'provider-launch-intent/1' or
            any(run.get(k) != record[k] for k in ('invocation_id','binding_sha256','intent_sha256','authority','selection'))):
        raise ValueError('preservation does not match registered launch')
    if workspace['state'] != 'unknown': raise ValueError('workspace already reconciled by another path')
    if assignment['state'] not in ('active','revoked','expired') or wp['state'] not in ('in_progress','paused'):
        raise ValueError('task is not eligible for unresolved invocation preservation')
    return assignment, worker, wp, workspace


def _version(state, targets):
    """Compare relevant authority metadata, not unrelated Worker revisions.

    Workspace/run/checkpoint identity, fences, contract, grants and resource state
    must stay unchanged. Other task commits are retained, never overwritten by a
    stale whole-Store copy. This is not a filesystem version or writer-stop proof.
    """
    assignment, worker, wp, workspace = targets
    snapshot=state['snapshot'];project=dict(snapshot['project']);project.pop('revision')
    runtime=state.get('worker_runtime');member=None if runtime is None else runtime['workers'][worker['id']]
    return fingerprint(dict(store_id=state['store_id'],format=state['format'],project=project,
        assignment=assignment,worker=worker,work_package=wp,workspace=workspace,
        definitions={k:snapshot[k] for k in ('roles','providers','hosts','authorizations')},
        session=find(snapshot['sessions'],assignment['session_ref']),
        checkpoints=[c for c in snapshot['checkpoints'] if c['wp_ref']==wp['id']],
        token=state['tokens'].get(wp['id']),delivery=state['deliveries'].get(wp['id']),
        runtime=None if member is None else dict(worker=member,policy=runtime['policy'],
            group=runtime['groups'][member['quota_group']])))


def unknown_invocation(record):
    return dict(id='provider-'+record['invocation_id'],
        intent='Reconcile provider execution and all writer stop: '+record['intent_sha256'],
        reconciliation='Main process observation is insufficient; retain original launch, captured evidence and workspace until trusted full-writer and external-effect reconciliation.')


def _fence(state, targets, record):
    assignment, worker, wp, workspace=targets
    run=workspace['run'];unknown=copy.deepcopy(run.get('unknown_operations',[]))
    operation=unknown_invocation(record)
    existing=[x for x in unknown if x['id']==operation['id']]
    if existing and existing!=[operation]:raise ValueError('unknown operation identity conflict')
    if not existing:unknown.append(operation)
    run['unknown_operations']=unknown
    if assignment['state']=='active':
        assignment.update(state='revoked',revocation_reason='provider invocation requires recovery reconciliation')
    if wp['state']!='paused':wp.update(state='paused',revision=wp['revision']+1)
    workspace['handoff_required']=True
    if 'worker_runtime' in state:
        state['worker_runtime']['workers'][worker['id']]['stop_confirmed']=False
        lifecycle.refresh(state,worker['id'])


def preserve_invocation(executor, invocation_id, *, operation_id, completed=(), remaining=(), evidence_refs=()):
    """Observe, capture/verify outside the Store lock, then compare and commit.

    Even an observed main-process exit is provisional for recovery. No PID stop,
    release, native resume, output application or delivery occurs here. A state
    conflict leaves artifacts and the existing unknown workspace intact. Retry
    explicitly with the same operation ID after reconciling the latest state.
    """
    bridge=executor.reservations
    if not isinstance(bridge,StoreBinding):raise ValueError('Store-bound preservation required')
    if not isinstance(operation_id,str) or not ID.fullmatch(operation_id):raise ValueError('operation identity')
    narratives={}
    for name,values in [('completed',completed),('remaining',remaining),('evidence_refs',evidence_refs)]:
        if (not isinstance(values,(tuple,list)) or len(values)>64 or
                any(not isinstance(v,str) or not v.strip() or len(v.encode())>4096 for v in values)):
            raise ValueError('bounded checkpoint narrative required')
        narratives[name]=list(values)
    record=executor.status(invocation_id=invocation_id)
    if record['state'] not in ('exited','stopped','timed_out','output_limited','outcome_unknown'):
        raise ValueError('running invocation requires stop/reconciliation before terminal preservation')
    if record['stdout_sha256'] is not None or record['stderr_sha256'] is not None:
        executor.result(invocation_id=invocation_id)  # Hash failures cannot become unknown output.
    else:
        bridge.observe_terminal(record)
    intent=fingerprint(dict(invocation_id=invocation_id,binding_sha256=record['binding_sha256'],
                            intent_sha256=record['intent_sha256'],**narratives))
    with authority_lock(bridge.store.root):
        state=bridge.store._read()
        targets=_targets(state,bridge,record)
        version=_version(state,targets)
        saved=targets[3]['run'].get('preservations',{}).get(operation_id)
        if saved is not None and saved['intent']!=intent:
            raise ValueError('preservation operation reused for changed intent')

    # The detached state is private to this call. All Git, scanning, copying and
    # manifest verification happen without the shared authority lock.
    if saved is not None:
        result=copy.deepcopy(saved['result'])
    else:
        _fence(state,targets,record)
        receipt=handoff.capture_checkpoint_state(bridge.store,state,bridge.authority,bridge.actor,**narratives)
        result=dict(format='provider-preservation/1',selection=copy.deepcopy(record['selection']),
            invocation_id=invocation_id,operation_id=operation_id,**receipt,
            provisional=True,writer_stop_confirmed=False,recovery_ready=False,engineering_accepted=False)
        targets[3]['run'].setdefault('preservations',{})[operation_id]=dict(intent=intent,result=copy.deepcopy(result))
    manifest=load_snapshot(safe_path(bridge.store.root,result['path']),result['manifest_sha256'])
    handoff.check_workspace_snapshot(bridge.store.root,targets[3],manifest)

    with authority_lock(bridge.store.root):
        latest=bridge.store._read()
        current=_targets(latest,bridge,record)
        if _version(latest,current)!=version:
            raise ValueError('preservation state changed during file work; reconcile before retry')
        if saved is not None:return result  # No revision or snapshot side effect.
        # Apply only this invocation's delta to the fresh Store. In particular,
        # retain other Workers' heartbeats, fences, operations and checkpoints.
        for destination,prepared in zip(current,targets):
            destination.clear();destination.update(copy.deepcopy(prepared))
        worker_id=targets[1]['id']
        if 'worker_runtime' in state:
            latest['worker_runtime']['workers'][worker_id]=copy.deepcopy(state['worker_runtime']['workers'][worker_id])
        latest['snapshot']['checkpoints'].append(copy.deepcopy(find(state['snapshot']['checkpoints'],result['checkpoint_id'])))
        return handoff.commit(bridge.store,latest,'provider-checkpoint',result)
