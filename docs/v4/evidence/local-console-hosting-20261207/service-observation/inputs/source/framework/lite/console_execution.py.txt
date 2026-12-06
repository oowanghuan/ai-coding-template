"""Fixed synthetic fixture execution, ONLY inside a separately admitted launcher.

No environment admission is established here. In particular runner.run's old
macOS sandbox policy is NOT current M5 admission. The trusted caller must supply
an actual invocation callable from its independently reviewed execution boundary;
there is no boolean/string admission switch or default local-execution fallback.
Do not run/import this candidate on the credentialed host to test that boundary.

The input journal records original requests and observed calls, not task state.
Store receipts and current assignment/workspace/delivery facts remain authority.
An attempted call without a durably verified observation blocks further calls,
even if a receipt later appears. Rebinding an invocation cannot clear that fact.
This finite slice never invokes a provider, creates a worker/session, signs a
Gate result or writes Store acceptance. Exported bytes still need independent
collector/Gate validation and the existing acceptance contract.
"""
import copy
import hashlib
import re

from framework.core.protocol import timestamp, overlap
from framework.lite.delivery import extract_document_delivery
from framework.local.intake import request_checked
from framework.local import lifecycle
from framework.local.storage import fingerprint
from framework.local.store import Store, find, now


STEPS = ('claim', 'prepare', 'run', 'submit', 'release', 'export')
ACTIONS = dict(claim='claim', prepare='start', run='run-begin', submit='submit',
               release='release', export='export-delivery')
STAGES = dict(claim='claimed', prepare='prepared', run='ran', submit='submitted',
              release='released', export='exported')


def exact(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError('exact fixture input fields required')


def original_request(value):
    return {key: copy.deepcopy(value[key]) for key in ('operation_id', 'payload')}


def execute_fixture_operation(invocation):
    """Future admitted-launcher target, not an admission check or public RPC.

    The caller must already run the complete fixed candidate in a reviewed,
    credential-free boundary. This function intentionally has no CLI/server and
    does not read environment flags as proof of admission. Its return value is
    not a receipt: the orchestration independently checks Store after each call.
    This original entry retains the Darwin runner; it never selects a Linux
    fallback based on the host OS or a browser/configuration field.
    """
    return _execute_fixture_operation(invocation, _darwin_fixture_run)


def execute_linux_fixture_operation(invocation):
    """Explicit fixed Linux synthetic entry for an independently admitted domain.

    The complete controller/fixture/worker lifetime must already be inside the
    exact reviewed, credential-free Linux boundary. This callable does not
    establish that boundary and is never installed as a default invocation.
    It accepts the original invocation contract, not a backend/command selector.
    Only the fixed run step differs; original operations, CAS, claim/prepare,
    submission and export keep their existing Store authority and provenance.
    """
    return _execute_fixture_operation(invocation, _linux_fixture_run)


def _darwin_fixture_run(*args, **kwargs):
    from framework.local.runner import run
    return run(*args, **kwargs)


def _linux_fixture_run(*args, **kwargs):
    from framework.local.linux_fixture_runner import run
    return run(*args, **kwargs)


def _execute_fixture_operation(invocation, fixed_run):
    # Private routing dependency selected by the two fixed entry points above;
    # neither invocation JSON nor browser input can provide it. Not admission.
    exact(invocation, ('format', 'root', 'request', 'content'))
    if invocation['format'] != 'console-fixture-invocation/1':
        raise ValueError('unknown fixed invocation format')
    request = invocation['request']
    exact(request, ('step', 'action', 'actor', 'operation_id', 'payload', 'expected_revision'))
    step = request['step']
    if step not in STEPS or request['action'] != ACTIONS[step]:
        raise ValueError('unknown fixed fixture operation')
    root = invocation['root']; payload = request['payload']
    if step != 'run' and invocation['content'] is not None:
        raise ValueError('content is confined to the fixed run invocation')
    if step == 'prepare':
        from framework.local.runner import prepare
        return prepare(root, payload, request['actor'], request['expected_revision'], request['operation_id'])
    if step == 'run':
        content = invocation['content']
        if not isinstance(content, str) or hashlib.sha256(content.encode()).hexdigest() != payload['content_sha256']:
            raise ValueError('fixed synthetic content differs')
        credentials = {key: payload[key] for key in ('assignment_id', 'epoch', 'token')}
        return fixed_run(root, credentials, request['actor'], payload['path'], content,
                   request['operation_id'], request['expected_revision'],
                   delay_seconds=payload['delay_seconds'], timeout=payload['timeout'])
    if step == 'export':
        if Store(root).inspect()['state']['revision'] != request['expected_revision']:
            raise ValueError('original export observation revision changed')
        return extract_document_delivery(root, payload)
    return Store(root).change(request['action'], payload, request['actor'],
                              request['expected_revision'], request['operation_id'])


class ConsoleExecution:
    """Called under the original ConsoleBootstrap lifecycle lock only."""
    def __init__(self, *, root, flow_inputs, flow_status, original, preserve):
        self.root = root
        self.store = Store(root)
        self._flow_inputs = flow_inputs
        self._flow_status = flow_status
        self._preserve = preserve
        self.inputs = copy.deepcopy(original)
        self.invoke = None
        self._blocked = False
        if original is not None:
            self._shape()

    def _shape(self):
        value = self.inputs
        exact(value, ('format', 'handle', 'wp_id', 'registration_sha256', 'authorization_sha256', 'fixture', 'operations'))
        if value['format'] != 'console-fixture-execution/1':
            raise ValueError('unknown fixture provenance format')
        fixture = value['fixture']
        exact(fixture, ('worker_id', 'session_id', 'actor', 'path', 'content', 'lease_seconds', 'timeout'))
        self._fixture_shape(fixture)
        operations = value['operations']
        if type(operations) is not list or len(operations) > len(STEPS):
            raise ValueError('invalid fixture operation sequence')
        for index, row in enumerate(operations):
            exact(row, ('request', 'attempted', 'observed', 'receipt_sha256'))
            request = row['request']
            exact(request, ('step', 'action', 'actor', 'operation_id', 'payload', 'expected_revision'))
            step = STEPS[index]
            if (request['step'] != step or request['action'] != ACTIONS[step]
                    or request['actor'] != fixture['actor'] or request['operation_id'] != self._operation_id(step)
                    or type(request['expected_revision']) is not int or request['expected_revision'] < 0
                    or row['attempted'] is not True or type(row['observed']) is not bool
                    or (row['observed'] and (not isinstance(row['receipt_sha256'], str)
                        or re.fullmatch('[0-9a-f]{64}', row['receipt_sha256']) is None))
                    or (not row['observed'] and row['receipt_sha256'] is not None)
                    or (index < len(operations) - 1 and not row['observed'])):
                raise ValueError('original fixture request/attempt provenance differs')

    @staticmethod
    def _fixture_shape(fixture):
        for field in ('worker_id', 'session_id', 'actor'):
            if not isinstance(fixture[field], str) or not fixture[field] or len(fixture[field]) > 256:
                raise ValueError('fixed trusted worker identity required')
        request_checked(dict(goal='fixed fixture scope', allowed_paths=[fixture['path']],
            acceptance=dict(positive=['fixed output'], negative=['no other output'])))
        if (not isinstance(fixture['content'], str) or not fixture['content']
                or len(fixture['content'].encode()) > 65536
                or type(fixture['lease_seconds']) is not int or not 1 <= fixture['lease_seconds'] <= 3600
                or type(fixture['timeout']) is not int or not 1 <= fixture['timeout'] <= 60):
            raise ValueError('bounded fixed synthetic fixture required')

    def _operation_id(self, step):
        return 'console:' + self._flow_inputs()['binding']['bootstrap_id'] + ':fixture:' + step

    def _save(self, value):
        self.inputs = copy.deepcopy(value)
        try:
            if self._preserve(copy.deepcopy(value)) is not True:
                raise ValueError('fixture original inputs were not durably confirmed')
        except BaseException:
            self._blocked = True
            raise

    def _base(self, handle):
        status = self._flow_status(dict(handle=handle))
        original = self._flow_inputs()
        if (status['registration']['status'] != 'committed'
                or status['authorization']['receipt_status'] != 'committed'
                or status['reconciliation_required'] or status['consistency_error_count']):
            raise ValueError('consistent original registration and authorization required')
        observed = self.store.inspect(); state = observed['state']; snapshot = state['snapshot']
        project = snapshot['project']
        if (observed['consistency_errors'] or state['revision'] != status['revision']
                or state['store_id'] != original['binding']['store_id']
                or project['id'] != original['binding']['project_id']
                or project['paused'] or project['budget'] != 'available'):
            raise ValueError('current project authority or budget does not permit fixture request')
        request = original['authorization']['payload']
        draft = original['registration']['payload']; initial = draft['work_package']
        wp = find(snapshot['work_packages'], initial['id'])
        grant_id = 'auth-document-' + fingerprint(dict(request=request, issuer=original['binding']['actor']))[:24]
        grant = find(snapshot['authorizations'], grant_id)
        expected = dict(id=grant_id, issuer=original['binding']['actor'], decision_ref=request['decision_ref'],
            wp_refs=[wp['id']], role_refs=[wp['accountable_role']], environment_refs=request['environment_refs'],
            allowed_paths=initial['allowed_paths'], external_effects=[], state='granted', expires_at=request['expires_at'])
        mutable = {'state', 'revision', 'authorization_ref', 'assignment_ref', 'implementer', 'blocking_conditions'}
        if (grant != expected or timestamp(grant['expires_at']) <= timestamp(now())
                or wp['authorization_ref'] != grant_id or wp['blocking_conditions']
                or any(wp[key] != value for key, value in initial.items() if key not in mutable)):
            raise ValueError('original document definition or current finite grant changed')
        return status, state, wp, grant

    def configure(self, *, worker_id, session_id, actor, path, content, invoke, lease_seconds=180, timeout=20):
        if not callable(invoke):
            raise ValueError('actual trusted invocation dependency required; no admission flags')
        fixture = dict(worker_id=worker_id, session_id=session_id, actor=actor, path=path,
                       content=content, lease_seconds=lease_seconds, timeout=timeout)
        self._fixture_shape(fixture)
        flow = self._flow_inputs(); handle = flow['handle']
        status, state, wp, grant = self._base(handle)
        if path not in wp['allowed_paths']:
            raise ValueError('fixed fixture output must equal an original allowed document path')
        worker = find(state['snapshot']['workers'], worker_id)
        session = find(state['snapshot']['sessions'], session_id)
        if (worker['principal'] != actor or session['worker_ref'] != worker_id
                or worker['host_ref'] not in grant['environment_refs'] or wp['kind'] not in worker['capabilities']
                or wp['accountable_role'] not in worker['role_refs']):
            raise ValueError('fixed registered synthetic worker/session differs')
        value = dict(format='console-fixture-execution/1', handle=handle, wp_id=wp['id'],
            registration_sha256=fingerprint(flow['registration']),
            authorization_sha256=fingerprint(flow['authorization']), fixture=fixture, operations=[])
        if self.inputs is not None:
            if {k: v for k, v in self.inputs.items() if k != 'operations'} != {k: v for k, v in value.items() if k != 'operations'}:
                raise ValueError('fixed original execution binding cannot be replaced')
        else:
            if wp['assignment_ref'] is not None or wp['id'] in state['deliveries']:
                raise ValueError('cannot adopt an existing task execution')
            if any(self._operation_id(step) in state['operations'] for step in STEPS):
                raise ValueError('original execution operations exist without inputs')
            self._save(value)
        self.invoke = invoke  # A dependency, never an asserted environment GO.
        return self.status(dict(handle=handle))

    def _credentials(self, state):
        request = self.inputs['operations'][0]['request']
        receipt = state['operations'].get(request['operation_id'])
        if receipt is None:
            raise ValueError('original claim receipt missing')
        result = receipt['result']
        return {key: result[key] for key in ('assignment_id', 'epoch', 'token')}

    def _payload(self, step, state):
        fixture = self.inputs['fixture']
        if step == 'claim':
            return dict(wp_id=self.inputs['wp_id'], worker_id=fixture['worker_id'],
                        session_id=fixture['session_id'], lease_seconds=fixture['lease_seconds'])
        credentials = self._credentials(state)
        if step in ('prepare', 'release'):
            return credentials
        if step == 'run':
            return dict(credentials, path=fixture['path'], content_sha256=hashlib.sha256(fixture['content'].encode()).hexdigest(),
                        delay_seconds=0, timeout=fixture['timeout'])
        if step == 'submit':
            return dict(credentials, path=fixture['path'], sha256=hashlib.sha256(fixture['content'].encode()).hexdigest())
        flow = self._flow_inputs()
        submission = next(row['request'] for row in self.inputs['operations'] if row['request']['step'] == 'submit')
        return dict(registration=original_request(flow['registration']), authorization=original_request(flow['authorization']),
                    submission=original_request(submission))

    def _receipt(self, state, row):
        request = row['request']; step = request['step']
        if request['payload'] != self._payload(step, state):
            raise ValueError('original execution payload binding differs')
        if step == 'export':
            if request['expected_revision'] != state['revision']:
                raise ValueError('original export observation revision changed')
            captured = extract_document_delivery(self.root, request['payload'])
            if (captured['delivery_bytes'] != self.inputs['fixture']['content'].encode()
                    or self.store.inspect()['state'] != state):
                raise ValueError('exported bytes differ from the original fixed fixture')
            return fingerprint(dict(binding=captured['binding'], authority_sha256=captured['authority_sha256'],
                                    content_sha256=hashlib.sha256(captured['delivery_bytes']).hexdigest()))
        receipt = state['operations'].get(request['operation_id'])
        if (receipt is None or receipt['action'] != request['action'] or receipt['actor'] != request['actor']
                or receipt['status'] != 'committed' or receipt['revision'] != request['expected_revision'] + 1
                or receipt['intent'] != fingerprint(dict(action=request['action'], payload=request['payload'], actor=request['actor']))):
            raise ValueError('original execution receipt is absent or changed')
        fixture = self.inputs['fixture']; credentials = self._credentials(state)
        assignment = find(state['snapshot']['assignments'], credentials['assignment_id'])
        workspace = state['workspaces'][assignment['workspace_id']]
        if (assignment['worker_ref'] != fixture['worker_id'] or assignment['session_ref'] != fixture['session_id']
                or assignment['wp_ref'] != self.inputs['wp_id']
                or assignment['authority_epoch'] != credentials['epoch'] or assignment['fencing_token'] != credentials['token']):
            raise ValueError('claim assignment binding differs')
        if step == 'claim':
            expected = dict(credentials, workspace_id=assignment['workspace_id'], lease_expires_at=assignment['lease_expires_at'])
        elif step == 'prepare':
            expected = dict(workspace_id=assignment['workspace_id'], state='creating')
            if workspace['state'] not in ('prepared', 'finished'):
                raise ValueError('start receipt is not a prepared workspace')
        elif step == 'run':
            expected = dict(workspace_id=assignment['workspace_id'])
            run = workspace.get('run') or {}
            if (workspace['state'] != 'finished' or run.get('state') != 'finished'
                    or run.get('operation_id') != request['operation_id']
                    or type(run.get('pid')) is not int or run['pid'] <= 0
                    or type(run.get('exit_code')) is not int or run['exit_code'] != 0
                    or run.get('path') != fixture['path']
                    or run.get('content_sha256') != hashlib.sha256(fixture['content'].encode()).hexdigest()
                    or run.get('unknown_operations') or run.get('backend') not in (
                        None, 'fixed-synthetic-demo', 'linux-fixed-synthetic-demo')):
                raise ValueError('run intent is not a completed fixed synthetic run')
        elif step == 'submit':
            expected = dict(delivery_id=self.inputs['wp_id'], sha256=request['payload']['sha256'], accepted=False)
            delivered = state['deliveries'].get(self.inputs['wp_id'])
            if delivered is None or any(delivered.get(k) != v for k, v in request['payload'].items()):
                raise ValueError('submitted delivery differs')
        else:
            expected = dict(state='released')
            if assignment['state'] != 'released':
                raise ValueError('release receipt is not a released assignment')
        if receipt['result'] != expected:
            raise ValueError('original execution result differs')
        return fingerprint(receipt)

    def _observe(self, handle):
        status, state, wp, grant = self._base(handle)
        flow = self._flow_inputs(); value = self.inputs
        if (value['handle'] != handle or value['wp_id'] != wp['id']
                or value['registration_sha256'] != fingerprint(flow['registration'])
                or value['authorization_sha256'] != fingerprint(flow['authorization'])):
            raise ValueError('original execution belongs to another flow')
        self._shape()
        fixture = value['fixture']; worker = find(state['snapshot']['workers'], fixture['worker_id'])
        session = find(state['snapshot']['sessions'], fixture['session_id'])
        if (worker['principal'] != fixture['actor'] or session['worker_ref'] != worker['id']
                or session['provider_ref'] != worker['provider_ref'] or session['host_ref'] != worker['host_ref']
                or worker['host_ref'] not in grant['environment_refs'] or fixture['path'] not in wp['allowed_paths']
                or wp['accountable_role'] not in worker['role_refs'] or wp['kind'] not in worker['capabilities']):
            raise ValueError('fixed worker/session or scope changed')
        stage = 'ready'
        for row in value['operations']:
            if not row['observed']:
                raise ValueError('attempted invocation requires trusted reconciliation, never replay')
            if self._receipt(state, row) != row['receipt_sha256']:
                raise ValueError('observed original receipt or export changed')
            stage = STAGES[row['request']['step']]
        if not value['operations']:
            if wp['assignment_ref'] is not None or wp['id'] in state['deliveries'] or wp['state'] != 'planned':
                raise ValueError('unexpected execution before original claim')
            if any(self._operation_id(step) in state['operations'] for step in STEPS):
                raise ValueError('original execution receipt exists without attempted inputs')
            active = [a for a in state['snapshot']['assignments'] if a['state'] in ('reserved', 'active')]
            if (worker['state'] not in ('available', 'busy') or worker['quota'] != 'available'
                    or sum(a['worker_ref'] == worker['id'] for a in active) >= worker['slots']
                    or any(overlap(p, q) for a in active for p in wp['allowed_paths'] for q in a['allowed_paths'])):
                raise ValueError('current worker quota, capacity or scope blocks the original claim')
            lifecycle.claimable(copy.deepcopy(state), worker['id'], now())
        else:
            credentials = self._credentials(state)
            assignment = find(state['snapshot']['assignments'], credentials['assignment_id'])
            workspace = state['workspaces'][assignment['workspace_id']]
            if (wp['assignment_ref'] != assignment['id'] or wp['implementer'] != fixture['actor']
                    or assignment['authority_epoch'] != state['snapshot']['project']['authority_epoch']
                    or state['tokens'][wp['id']] != assignment['fencing_token']
                    or assignment['base_sha'] != wp['baseline_sha'] or workspace['baseline_sha'] != wp['baseline_sha']
                    or assignment['allowed_paths'] != wp['allowed_paths']
                    or workspace['state'] in ('creating', 'launching', 'running', 'unknown', 'stopped')
                    or (workspace.get('run') or {}).get('unknown_operations')):
                raise ValueError('current task execution is changed or unresolved')
            if assignment['state'] != 'released' and timestamp(assignment['lease_expires_at']) <= timestamp(now()):
                raise ValueError('original execution lease expired')
            expected_assignment = 'reserved' if stage == 'claimed' else 'released' if stage in ('released', 'exported') else 'active'
            expected_workspace = 'planned' if stage == 'claimed' else 'prepared' if stage == 'prepared' else 'finished'
            if assignment['state'] != expected_assignment or workspace['state'] != expected_workspace:
                raise ValueError('current execution phase differs from the last observed original request')
            if expected_assignment == 'active':
                self.store.guard(credentials, fixture['actor'])
            elif expected_assignment == 'reserved':
                lifecycle.claimable(copy.deepcopy(state), worker['id'], now())
        if self.store.inspect()['state'] != state:
            raise ValueError('current authority changed during fixture request observation')
        return status, state, stage

    def status(self, payload):
        exact(payload, ('handle',))
        base = self._flow_status(payload)  # Original handle/identity only, no writes.
        result = dict(format='lite-console-execution/1', source='synthetic_fixture',
            project_id=base['project_id'], handle=payload['handle'], wp_id=base['wp_id'],
            configured=self.inputs is not None, stage='not_configured', reconciliation_required=False,
            invocation_available=self.invoke is not None, can_execute=False,
            delivery=dict(submitted=False, exported=False, sha256=None), engineering_accepted=False,
            provider_live=False, execution_admission='not_asserted')
        if self.inputs is None:
            return result
        try:
            _, state, stage = self._observe(payload['handle'])
            if self._blocked:
                raise ValueError('prior invocation or persistence outcome unresolved')
            result['stage'] = stage
            result['can_execute'] = self.invoke is not None and stage != 'exported'
            done = [row['request']['step'] for row in self.inputs['operations'] if row['observed']]
            result['delivery'] = dict(submitted='submit' in done, exported='export' in done,
                sha256=hashlib.sha256(self.inputs['fixture']['content'].encode()).hexdigest() if 'submit' in done else None)
        except (ValueError, KeyError, TypeError, OSError):
            result.update(stage='blocked', reconciliation_required=True, can_execute=False)
        return result

    def execute(self, payload):
        exact(payload, ('handle', 'confirm'))
        if payload['confirm'] is not True:
            raise ValueError('explicit fixed fixture confirmation required')
        current = self.status(dict(handle=payload['handle']))
        if current['stage'] == 'exported':
            return current  # Observe the existing delivery, never repeat execution.
        if not current['can_execute']:
            raise ValueError('fixture execution unavailable or requires reconciliation')
        for step in STEPS[len(self.inputs['operations']):]:
            _, state, _ = self._observe(payload['handle'])
            request = dict(step=step, action=ACTIONS[step], actor=self.inputs['fixture']['actor'],
                operation_id=self._operation_id(step), payload=self._payload(step, state), expected_revision=state['revision'])
            value = copy.deepcopy(self.inputs)
            value['operations'].append(dict(request=request, attempted=True, observed=False, receipt_sha256=None))
            self._save(value)
            try:
                invocation = dict(format='console-fixture-invocation/1', root=str(self.root), request=copy.deepcopy(request),
                    content=self.inputs['fixture']['content'] if step == 'run' else None)
                self.invoke(invocation)  # Return values, including "pass", are not trusted evidence.
                _, after, _, _ = self._base(payload['handle'])
                checked = self._receipt(after, self.inputs['operations'][-1])
                observed = copy.deepcopy(self.inputs)
                observed['operations'][-1].update(observed=True, receipt_sha256=checked)
                self._save(observed)
            except BaseException:
                self._blocked = True
                raise
        return self.status(dict(handle=payload['handle']))

    def capture(self, *, handle):
        """Trusted-only current bytes and original request references for quality."""
        status = self.status(dict(handle=handle))
        if status['stage'] != 'exported' or status['reconciliation_required']:
            raise ValueError('observed original export required')
        request = self.inputs['operations'][-1]['request']['payload']
        return dict(original_delivery_requests=copy.deepcopy(request),
                    captured=extract_document_delivery(self.root, request))
