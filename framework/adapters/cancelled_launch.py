"""Read-only proof for one durably cancelled, never-spawned invocation.

This is not an OS process observer. Only the trusted ProcessExecutor branch
before its first Popen can create the cancellation receipt. The protected
journal and shared launch reservation must remain outside candidate write
access. Legacy unknowns, attempted launches and process exit are not proof.
"""
import copy
from pathlib import Path

from framework.local.launch_driver import read_file
from framework.local.storage import fingerprint
from .preservation import unknown_invocation
from .results import strict_json
from .store_binding import StoreBinding


class CancelledLaunchObserver:
    """Explicit trusted wiring for the empty execution-domain recovery case.

    Does not alter or rearm any launch reservation. The same invocation replay
    returns its original terminal record, and any other operation for the same
    Assignment/workspace remains rejected by the shared reservation mechanism.
    RecoveryController separately requires fencing, preservation and no external
    effects before consuming this observation. No default observer is installed.
    """
    def __init__(self, executor):
        if not isinstance(executor.reservations, StoreBinding):
            raise ValueError('Store-bound trusted executor required')
        self.executor = executor
        self.bridge = executor.reservations

    def __call__(self, request):
        executor = self.executor; bridge = self.bridge
        if not isinstance(request, dict): raise ValueError('bound recovery request required')
        expected = dict(format='provider-recovery-request/1', store_id=bridge.store_id,
            authority=bridge.authority, selection=bridge.selection,
            binding_sha256=executor.binding, contract_sha256=bridge.contract)
        if any(request.get(k) != v for k, v in expected.items()):
            raise ValueError('cancelled launch recovery binding mismatch')
        invocation_id = request.get('invocation_id')
        # Same lock/order as start: never race a live attempt or observe a
        # half-written invocation. No caller-provided status/receipt is accepted.
        with executor._lock():
            record = executor._read(invocation_id)
            cancellation = dict(format='provider-pre-spawn-cancellation/1',
                invocation_id=invocation_id, binding_sha256=executor.binding,
                intent_sha256=record['intent_sha256'], launch_attempted=False)
            if (record.get('format') != 'provider-invocation/1' or
                    record.get('invocation_id') != invocation_id or
                    record.get('state') != 'outcome_unknown' or
                    record.get('reason') != 'authority changed before launch' or
                    record.get('pre_spawn_cancellation') != cancellation or
                    record.get('pre_spawn_cancellation', {}).get('launch_attempted') is not False or
                    invocation_id in executor._live or
                    record.get('exit_code') is not None or
                    record.get('stdout_sha256') is not None or record.get('stderr_sha256') is not None or
                    record.get('writer_stop_confirmed') is not False or
                    record.get('engineering_accepted') is not False or
                    record.get('authority') != bridge.authority or
                    request.get('intent_sha256') != record['intent_sha256'] or
                    request.get('unknown_operations') != [unknown_invocation(record)]):
                raise ValueError('no durable pre-spawn cancellation; keep invocation unknown')
            value = strict_json(read_file(bridge.root/'launches.json'))
            if (not isinstance(value, dict) or set(value) != {'format', 'intents'} or
                    value['format'] != 'launch-reservations/1' or not isinstance(value['intents'], list)):
                raise ValueError('invalid shared launch reservation journal')
            reservation = dict(authority=copy.deepcopy(record['authority']), cwd=str(executor.cwd),
                journal_root=str(executor.root), invocation_id=invocation_id,
                binding_sha256=record['binding_sha256'], intent_sha256=record['intent_sha256'],
                selection=copy.deepcopy(record['selection']), state='launch_reserved')
            overlapping = []
            for prior in value['intents']:
                path = Path(prior['cwd'])
                if (prior['authority']['assignment_id'] == bridge.authority['assignment_id'] or
                        prior['authority']['workspace_id'] == bridge.authority['workspace_id'] or
                        path == executor.cwd or path in executor.cwd.parents or executor.cwd in path.parents):
                    overlapping.append(prior)
            if overlapping != [reservation]:
                raise ValueError('cancelled launch lacks its unique irreversible reservation')
            evidence = dict(cancellation_record=record, reservation=reservation)
        return dict(format='provider-recovery-observation/1', request_sha256=fingerprint(request),
            writers='sealed_and_stopped', external_effects='confirmed_absent',
            evidence_ref='protected-pre-spawn-cancellation:' + invocation_id,
            evidence_sha256=fingerprint(evidence))
