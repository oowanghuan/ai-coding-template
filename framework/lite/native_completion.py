"""One fixed native completion, journaled in the existing console provenance.

The concrete reader and RecoveryController are supplied by a trusted deployment
after independent domain admission. Types, review hashes and configuration do
not establish that admission. No observer is created from data, no invocation is
launched, no grant renewed, and no engineering acceptance is issued here.
Unreturned writes can only adopt complete original Store facts, never retry.
"""
import copy
import re

from framework.adapters.reconciliation import RecoveryController
from framework.core.protocol import timestamp
from framework.lite.native_check_result import NativeCheckResultReader
from framework.lite.native_task import PATHS, PROFILE, ARTIFACT
from framework.lite.native_capture import snapshot_file
from framework.local import handoff, lifecycle
from framework.local.runner import verify_workspace
from framework.local.storage import fingerprint
from framework.local.store import find, now
from framework.recovery.checkpoint import load_snapshot

HASH = re.compile(r'[0-9a-f]{64}\Z')
STEPS = ('check', 'reconcile', 'claim', 'restore', 'submit')
SPEC_KEYS = {'format','reader_spec','reader_binding','result_sha256','recovery_review_sha256',
             'executor_binding','contract_sha256','original_authority','worker_id','session_id','actor','lease_seconds'}


def require(value):
    if not value: raise ValueError('original native completion unresolved')


def validate(value):
    require(type(value) is dict and set(value) == {'format','spec','steps'}
            and value['format'] == 'native-completion/1')
    spec = value['spec']
    require(type(spec) is dict and set(spec) == SPEC_KEYS and spec['format'] == 'native-completion-spec/1'
            and type(spec['reader_spec']) is dict and fingerprint(spec['reader_spec']) == spec['reader_binding']
            and all(type(spec[key]) is str and HASH.fullmatch(spec[key]) for key in
                    ('reader_binding','result_sha256','recovery_review_sha256','executor_binding','contract_sha256'))
            and all(type(spec[key]) is str and spec[key] for key in ('worker_id','session_id','actor'))
            and type(spec['lease_seconds']) is int and 1 <= spec['lease_seconds'] <= 3600)
    authority = spec['original_authority']
    require(type(authority) is dict and set(authority) == {'assignment_id','workspace_id','epoch','token'}
            and all(type(authority[k]) is int and authority[k] > 0 for k in ('epoch','token'))
            and all(type(authority[k]) is str and authority[k] for k in ('assignment_id','workspace_id')))
    rows = value['steps']
    require(type(rows) is list and len(rows) <= len(STEPS))
    for index, row in enumerate(rows):
        require(type(row) is dict and set(row) == {'step','request','observed','result'}
                and row['step'] == STEPS[index] and type(row['request']) is dict
                and type(row['observed']) is bool and (row['result'] is None if not row['observed'] else type(row['result']) is dict)
                and (index == len(rows) - 1 or row['observed']))
        request = row['request']
        required = ({'operation_id','result_sha256'} if row['step']=='check' else
                    {'operation_id','invocation_id','expected_revision'} if row['step']=='reconcile' else
                    {'operation_id','payload','expected_revision'})
        require(set(request)==required and type(request['operation_id']) is str)
        if row['step']!='check': require(type(request['expected_revision']) is int and request['expected_revision']>=0)
        if 'payload' in request: require(type(request['payload']) is dict)
    if len(rows) > 1: require(rows[0]['result'].get('status') == 'passed')


def transition(previous, current):
    if current is None:
        require(previous is None); return
    validate(current)
    if previous is None:
        require(current['steps'] == []); return
    validate(previous)
    require(previous['spec'] == current['spec'])
    old, new = previous['steps'], current['steps']
    require(len(old) <= len(new) <= len(old) + 1)
    for index, row in enumerate(old):
        changed = new[index]
        require(row['step'] == changed['step'] and row['request'] == changed['request'])
        if row['observed']: require(row == changed)
        else: require(index == len(old)-1 and len(new) == len(old))
    if len(new) > len(old): require(not new[-1]['observed'] and new[-1]['result'] is None)


class NativeCompletion:
    def __init__(self, execution, *, reader, recovery, expected_result_sha256,
                 recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        self.owner = execution
        self._persistence_failed = False
        require(not execution._blocked)
        require(type(reader) is NativeCheckResultReader and type(recovery) is RecoveryController
                and reader.bridge.root == execution.root and recovery.bridge.store.root == execution.root
                and execution.inputs is not None and execution.capture_bridge is reader.bridge
                and execution.executor is not None and execution.executor is recovery.executor)
        self.reader, self.recovery = reader, recovery
        state = execution.store.inspect()['state']
        executor, record = execution._record(state)
        require(recovery.executor is executor and recovery.bridge is executor.reservations
                and record['authority'] == recovery.bridge.authority)
        observation = execution.inputs['observation']
        require(observation is not None and observation['attempt'] is not None and observation['result'] is not None
                and observation['attempt']['invocation_id'] == record['invocation_id'])
        self.spec = dict(format='native-completion-spec/1', reader_spec=copy.deepcopy(reader.spec), reader_binding=reader.binding,
            result_sha256=expected_result_sha256, recovery_review_sha256=recovery_review_sha256,
            executor_binding=executor.binding, contract_sha256=recovery.bridge.contract,
            original_authority=copy.deepcopy(record['authority']), worker_id=worker_id, session_id=session_id,
            actor=actor, lease_seconds=lease_seconds)
        value = dict(format='native-completion/1', spec=self.spec, steps=[])
        validate(value)
        current = execution.inputs.get('completion')
        if current is None:
            require(not execution._blocked)
            self._history()
            new = copy.deepcopy(execution.inputs)
            new.update(format=('console-native-execution/3' if 'checker' in new else 'console-native-execution/2'), completion=value)
            execution._save(new)
        else:
            validate(current); require(current['spec'] == self.spec)

    @property
    def value(self): return self.owner.inputs['completion']

    def _save(self, value):
        transition(self.value, value)
        new = copy.deepcopy(self.owner.inputs); new['completion'] = copy.deepcopy(value)
        try: self.owner._save(new)
        except BaseException:
            self._persistence_failed = True
            raise

    def _history(self):
        owner = self.owner; flow = owner._flow_inputs(); original = owner.inputs
        require(flow['binding'].get('task_profile') == PROFILE and original['handle'] == flow['handle']
                and original['registration_sha256'] == fingerprint(flow['registration'])
                and original['authorization_sha256'] == fingerprint(flow['authorization']))
        inspected = owner.store.inspect(); state = inspected['state']
        require(state['store_id'] == flow['binding']['store_id'])
        for name, action in (('registration','register-native-task'),('authorization','authorize-native-task')):
            request = flow[name]; receipt = state['operations'][request['operation_id']]
            require(receipt['status'] == 'committed' and receipt['action'] == action
                    and receipt['actor'] == flow['binding']['actor'] and receipt['revision'] == request['expected_revision'] + 1
                    and receipt['intent'] == fingerprint(dict(action=action, payload=request['payload'], actor=receipt['actor'])))
        wp = find(state['snapshot']['work_packages'], original['wp_id'])
        initial = flow['registration']['payload']['work_package']
        mutable = {'state','revision','authorization_ref','assignment_ref','implementer','blocking_conditions','checkpoint_ref'}
        require(all(wp.get(key) == val for key,val in initial.items() if key not in mutable)
                and wp['kind'] == 'code' and wp['allowed_paths'] == PATHS and not wp['external_effects'])
        request = flow['authorization']['payload']
        grant = find(state['snapshot']['authorizations'], wp['authorization_ref'])
        expected = dict(id='auth-native-'+fingerprint(dict(request=request,issuer=flow['binding']['actor']))[:24],
            issuer=flow['binding']['actor'], decision_ref=request['decision_ref'], wp_refs=[wp['id']],
            role_refs=[wp['accountable_role']], environment_refs=request['environment_refs'], allowed_paths=PATHS,
            external_effects=[], state='granted', expires_at=request['expires_at'])
        # A later revoked/expired state blocks new writes, not historical receipt reads.
        require({k:v for k,v in grant.items() if k != 'state'} == {k:v for k,v in expected.items() if k != 'state'})
        require(owner.executor is not None and owner.executor is self.recovery.executor)
        executor, record = owner._record(state)
        require(executor is self.recovery.executor and executor.binding == self.spec['executor_binding']
                and self.recovery.bridge.contract == self.spec['contract_sha256']
                and record['authority'] == self.spec['original_authority'])
        return state, wp, grant, record

    def _write_guard(self, expected_revision=None):
        state, wp, grant, record = self._history(); project = state['snapshot']['project']
        captured = self.owner.inputs['observation']['attempt']
        require(record['state']=='exited' and type(record['exit_code']) is int and record['exit_code']==0
                and record['invocation_id']==captured['invocation_id']
                and record['binding_sha256']==captured['binding_sha256']
                and record['intent_sha256']==captured['invocation_intent_sha256']
                and record['stdout_sha256']==captured['stdout_sha256']
                and record['stderr_sha256']==captured['stderr_sha256'])
        current = self.owner.store.inspect()
        require(not current['consistency_errors'] and current['state'] == state)
        for row in self.value['steps']:
            if row['observed']: require(self._observe(row,state) == row['result'])
        require(not project['paused'] and project['budget'] == 'available' and grant['state'] == 'granted'
                and timestamp(now()) < timestamp(grant['expires_at']) and not wp['blocking_conditions']
                and (expected_revision is None or state['revision'] == expected_revision))
        worker = find(state['snapshot']['workers'], self.spec['worker_id'])
        session = find(state['snapshot']['sessions'], self.spec['session_id'])
        require(worker['principal'] == self.spec['actor'] and worker['host_ref'] in grant['environment_refs']
                and 'code' in worker['capabilities'] and wp['accountable_role'] in worker['role_refs']
                and session['worker_ref'] == worker['id'] and session['host_ref'] == worker['host_ref']
                and session['provider_ref'] == worker['provider_ref'])
        return state, wp, grant, record

    def _checked(self):
        observation = self.owner.inputs['observation']
        return self.reader.read(capture_request=observation['attempt'], capture_result=observation['result'],
                                expected_result_sha256=self.spec['result_sha256'])

    def _operation(self, state, row, action):
        request = row['request']; receipt = state['operations'].get(request['operation_id'])
        require(receipt is not None and receipt['status'] == 'committed' and receipt['action'] == action
                and receipt['actor'] == self.spec['actor'] and receipt['revision'] == request['expected_revision'] + 1
                and receipt['intent'] == fingerprint(dict(action=action,payload=request['payload'],actor=self.spec['actor'])))
        return receipt

    def _credentials(self, state):
        row = self.value['steps'][2]; receipt = self._operation(state,row,'claim'); value = receipt['result']
        assignment = find(state['snapshot']['assignments'], value['assignment_id'])
        authority = dict(assignment_id=value['assignment_id'], epoch=value['epoch'], token=value['token'])
        old = self.spec['original_authority']
        require(type(value['token']) is int and value['token'] > old['token']
                and assignment['workspace_id'] == value['workspace_id'] and assignment['wp_ref'] == self.owner.inputs['wp_id']
                and assignment['worker_ref'] == self.spec['worker_id'] and assignment['session_ref'] == self.spec['session_id']
                and assignment['authority_epoch'] == value['epoch'] and assignment['fencing_token'] == value['token']
                and state['workspaces'][value['workspace_id']]['recovery_source'] == old['workspace_id'])
        return authority, state['workspaces'][value['workspace_id']]

    def _artifact(self, workspace, expected):
        path = verify_workspace(self.owner.root,workspace)
        require(fingerprint_bytes(snapshot_file(path, ARTIFACT, 65536)) == expected)

    def _observe(self, row, state):
        step, request = row['step'], row['request']; rows = self.value['steps']
        require(request['operation_id'] == self.owner._id('complete-'+step))
        if step == 'check':
            require(request == dict(operation_id=self.owner._id('complete-check'),result_sha256=self.spec['result_sha256']))
            return self._checked()
        if step == 'reconcile':
            old = self.spec['original_authority']; saved = state['workspaces'][old['workspace_id']]['run'].get('reconciliation')
            require(saved is not None)
            value = saved['result']
            bridge = self.recovery.bridge
            require(saved['intent'] == fingerprint(dict(invocation_id=request['invocation_id'],operation_id=request['operation_id'],
                store_id=bridge.store_id,authority=bridge.authority,selection=bridge.selection,
                binding_sha256=self.recovery.executor.binding,contract_sha256=bridge.contract)))
            require(value['operation_id'] == request['operation_id'] and value['invocation_id'] == request['invocation_id']
                    and value['writer_stop_confirmed'] is True and value['recovery_ready'] is True
                    and value['execution_authorized'] is False and value['engineering_accepted'] is False)
            matches = [r for r in state['operations'].values() if r['action'] == 'provider-reconcile' and r['result'] == value]
            require(len(matches) == 1 and matches[0]['status'] == 'committed' and matches[0]['intent'] == fingerprint(value))
            original = value['original_request']; observed = value['observation']
            captured = self.owner.inputs['observation']
            require(original['store_id'] == bridge.store_id and original['authority'] == old
                    and original['invocation_id'] == captured['attempt']['invocation_id']
                    and original['binding_sha256'] == self.spec['executor_binding']
                    and original['intent_sha256'] == captured['attempt']['invocation_intent_sha256']
                    and original['contract_sha256'] == bridge.contract
                    and original['preservation_operation_id'] == captured['attempt']['preservation_operation_id']
                    and original['checkpoint_id'] == captured['result']['checkpoint_id']
                    and original['checkpoint']['manifest_sha256'] == captured['result']['checkpoint_manifest_sha256'])
            require(set(observed) == {'format','request_sha256','writers','external_effects','evidence_ref','evidence_sha256'}
                    and observed['format'] == 'provider-recovery-observation/1' and observed['request_sha256'] == fingerprint(original)
                    and observed['writers'] == 'sealed_and_stopped' and observed['external_effects'] == 'confirmed_absent'
                    and type(observed['evidence_ref']) is str and observed['evidence_ref'].strip()
                    and type(observed['evidence_sha256']) is str and HASH.fullmatch(observed['evidence_sha256'])
                    and re.fullmatch(r'checkpoint-[a-z0-9-]+',value['checkpoint_id'])
                    and value['path'] == '.ai-org/checkpoints/'+value['checkpoint_id'])
            manifest = load_snapshot(self.owner.root / value['path'],value['manifest_sha256'])
            require(manifest['context']['unknown_operations'] == [] and manifest['context']['assignment_ref'] == old['assignment_id']
                    and manifest['files'][ARTIFACT]['sha256'] == rows[0]['result']['artifact_sha256'])
            return dict(receipt=copy.deepcopy(value),store_receipt_sha256=fingerprint(matches[0]))
        if step == 'claim':
            require(request['payload'] == dict(wp_id=self.owner.inputs['wp_id'],worker_id=self.spec['worker_id'],
                session_id=self.spec['session_id'],lease_seconds=self.spec['lease_seconds']))
            receipt = self._operation(state,row,'claim'); self._credentials(state)
            return dict(receipt=copy.deepcopy(receipt),receipt_sha256=fingerprint(receipt))
        credentials, workspace = self._credentials(state)
        if step == 'restore':
            require(request['payload'] == credentials)
            receipt = self._operation(state,row,'start')
            source = rows[1]['result']['receipt']; restored = workspace.get('restored')
            require(type(restored) is dict and set(restored) == {'manifest_sha256','changed_paths'}
                    and restored['manifest_sha256'] == source['manifest_sha256']
                    and workspace['state'] in ('prepared','finished') and workspace['run'] is None)
            commits = [r for r in state['operations'].values() if r['action'] == 'restore-handoff'
                and r['result'] == dict(assignment_id=credentials['assignment_id'],**restored)]
            require(len(commits) == 1 and commits[0]['status'] == 'committed'
                    and commits[0]['intent'] == fingerprint(commits[0]['result']))
            self._artifact(workspace, rows[0]['result']['artifact_sha256'])
            return dict(start_receipt_sha256=fingerprint(receipt),restored=copy.deepcopy(restored),
                        restore_receipt_sha256=fingerprint(commits[0]))
        require(step == 'submit' and request['payload'] == dict(credentials,path=ARTIFACT,sha256=rows[0]['result']['artifact_sha256']))
        receipt = self._operation(state,row,'submit'); delivered = state['deliveries'][self.owner.inputs['wp_id']]
        require(receipt['result'] == dict(delivery_id=self.owner.inputs['wp_id'],sha256=rows[0]['result']['artifact_sha256'],accepted=False)
                and all(delivered[k] == v for k,v in request['payload'].items()))
        self._artifact(workspace,delivered['sha256'])
        return dict(receipt=copy.deepcopy(receipt),receipt_sha256=fingerprint(receipt))

    def _verified(self):
        validate(self.value); require(self.value['spec'] == self.spec)
        state, wp, grant, record = self._history()
        for row in self.value['steps']:
            if row['observed']: require(self._observe(row,state) == row['result'])
        return state, wp, grant, record

    def collect(self):
        require(not self._persistence_failed and not self.owner._blocked)
        self._verified()
        while True:
            rows = self.value['steps']
            if rows and not rows[-1]['observed']:
                # Unknown effects are never reissued. Only complete original
                # facts can be adopted read-only, even after response loss.
                state, _, _, _ = self._history()
                result = self._observe(rows[-1],state)
                value = copy.deepcopy(self.value); value['steps'][-1].update(observed=True,result=result)
                self._save(value)
            rows = self.value['steps']
            if len(rows) == 5 or (rows and rows[0]['result']['status'] == 'failed'): return self.status()
            step = STEPS[len(rows)]
            state, wp, _, record = self._history() if step == 'check' else self._write_guard()
            if step == 'check': request = dict(operation_id=self.owner._id('complete-check'),result_sha256=self.spec['result_sha256'])
            elif step == 'reconcile': request = dict(operation_id=self.owner._id('complete-reconcile'),
                invocation_id=record['invocation_id'],expected_revision=state['revision'])
            elif step == 'claim': request = dict(operation_id=self.owner._id('complete-claim'),expected_revision=state['revision'],
                payload=dict(wp_id=wp['id'],worker_id=self.spec['worker_id'],session_id=self.spec['session_id'],lease_seconds=self.spec['lease_seconds']))
            else:
                credentials, workspace = self._credentials(state)
                payload = credentials if step == 'restore' else dict(credentials,path=ARTIFACT,sha256=rows[0]['result']['artifact_sha256'])
                if step == 'submit': self._artifact(workspace,payload['sha256'])
                request = dict(operation_id=self.owner._id('complete-'+step),expected_revision=state['revision'],payload=payload)
            value = copy.deepcopy(self.value)
            value['steps'].append(dict(step=step,request=request,observed=False,result=None)); self._save(value)
            if step != 'check': self._write_guard(request['expected_revision'])
            if step == 'reconcile': self.recovery.reconcile(invocation_id=request['invocation_id'],operation_id=request['operation_id'])
            elif step == 'claim': self.owner.store.change('claim',request['payload'],self.spec['actor'],request['expected_revision'],request['operation_id'])
            elif step == 'restore': handoff.prepare_handoff(self.owner.root,request['payload'],self.spec['actor'],request['expected_revision'],request['operation_id'])
            elif step == 'submit': self.owner.store.change('submit',request['payload'],self.spec['actor'],request['expected_revision'],request['operation_id'])
            # Next iteration adopts original facts. Any exception leaves the
            # persisted attempt intact; neither this method nor restart retries.

    def status(self):
        """Read-only projection. No receipt adoption or unknown reset here."""
        require(not self._persistence_failed and not self.owner._blocked)
        self._verified(); rows = self.value['steps']
        checked = rows[0]['result'] if rows and rows[0]['observed'] else None
        submitted = len(rows) == 5 and rows[-1]['observed']
        pending = bool(rows and not rows[-1]['observed'])
        recovered = len(rows) >= 2 and rows[1]['observed']
        can_collect = False
        if not pending and not submitted and (checked is None or checked['status'] == 'passed'):
            try:
                if checked is None: checked = self._checked()
                self._write_guard(); can_collect = checked['status'] == 'passed'
            except (ValueError,KeyError,OSError,TypeError): pass
        return dict(checks=checked,submitted=submitted,recovered=recovered,
                    reconciliation_required=pending,can_collect=can_collect)


def fingerprint_bytes(raw):
    import hashlib
    return hashlib.sha256(raw).hexdigest()
