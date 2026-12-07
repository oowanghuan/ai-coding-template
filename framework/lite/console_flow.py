"""Bounded, transport-free console orchestration for a trusted fixture controller.

Only ``handle`` is a browser interface. Construction, ``original_inputs`` and
``provide_authorization`` belong to the trusted controller, never browser RPC.
The controller must durably preserve each input bundle before ``preserve``
returns True, retain its prior versions, and restore the last version after failure.
Its artifact writer must reject fresh creation over existing provenance; this
module does not discover or overwrite a controller's private request artifacts.
Bundles are request provenance, NOT task state, approval evidence or a new PMO
ledger. Store remains authoritative. This module supplies no HTTP server, caller
authentication, filesystem sealing, worker execution or independent acceptance.
Drafts may be replaced before any write attempt, invalidating the old handle.
After an attempt a bootstrap has one immutable draft; another bootstrap is an explicit
trusted controller decision, not automatic recovery from missing original inputs.
The RLock serializes one instance only. The trusted bootstrap must fence every
other instance/process, preserve and restore the LATEST complete input bundle,
and establish that prior writers have stopped before reopening. Passing an old
pre-attempt bundle or fresh=True is not recovery. This module cannot prove those
external controller obligations and must not be exposed as a general service.
"""
import copy
import re
import threading
import uuid

from framework.local.intake import plan_document_task, request_checked
from framework.local.storage import fingerprint, root_path
from framework.local.store import Store
from framework.local.task_authorization import FIELDS
from framework.lite.native_task import REQUEST as NATIVE_REQUEST


def exact(value, fields):
    if not isinstance(value, dict) or set(value) != set(fields):
        raise ValueError('exact input fields required')


class ConsoleFlow:
    def __init__(self, *, root, project_id, actor, allowed_paths, bootstrap_id,
                 original_inputs, preserve, fresh=False, task_profile=None):
        self.root = root_path(root)
        if not isinstance(bootstrap_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', bootstrap_id):
            raise ValueError('trusted bootstrap identifier required')
        from framework.lite.native_task import PROFILE, REQUEST
        if task_profile not in (None, PROFILE): raise ValueError('unsupported trusted task profile')
        self.task_profile = task_profile
        self.source = 'native_task' if task_profile else 'synthetic_fixture'
        self.profile_fields = {'task_profile': task_profile} if task_profile else {}
        self.register_action = 'register-native-task' if task_profile else 'register-document-task'
        self.authorize_action = 'authorize-native-task' if task_profile else 'authorize-document-task'
        self.grant_prefix = 'auth-native-' if task_profile else 'auth-document-'
        if task_profile and allowed_paths != REQUEST['allowed_paths']: raise ValueError('fixed native scope required')
        checked = request_checked(REQUEST if task_profile else dict(goal='scope validation', allowed_paths=allowed_paths,
            acceptance=dict(positive=['scope'], negative=['scope'])), task_profile=task_profile)
        if not callable(preserve) or type(fresh) is not bool:
            raise ValueError('trusted durable input preservation required')
        self.actor = actor
        self.store = Store(self.root)
        self._lock = threading.RLock()
        self._blocked = False
        self._preserve = preserve
        state = self.store.inspect()['state']
        project = state['snapshot']['project']
        if project['id'] != project_id or project['profile'] != 'lite' or actor not in project['owner_principals']:
            raise ValueError('trusted fixture identity mismatch')
        self.binding = dict(bootstrap_id=bootstrap_id, root_sha256=fingerprint(str(self.root)),
            project_id=project_id, actor=actor, allowed_paths=checked['allowed_paths'], store_id=state['store_id'], **self.profile_fields)
        self.registration_id = 'console:' + bootstrap_id + ':register'
        if fresh:
            if original_inputs is not None or self.registration_id in state['operations']:
                raise ValueError('fresh bootstrap cannot replace existing original inputs or operations')
            self.inputs = dict(format='console-flow-inputs/1', binding=self.binding,
                               handle=None, registration=None, authorization=None, attempted=[])
            self._persist(self.inputs)
        else:
            if original_inputs is None:
                raise ValueError('missing original inputs; restore provenance, never reconstruct')
            self.inputs = copy.deepcopy(original_inputs)
            self._validate_inputs()
        self._state()

    def _validate_inputs(self):
        value = self.inputs
        exact(value, ('format', 'binding', 'handle', 'registration', 'authorization', 'attempted'))
        if value['format'] != 'console-flow-inputs/1' or value['binding'] != self.binding:
            raise ValueError('original inputs belong to another trusted bootstrap')
        if (not isinstance(value['attempted'], list) or
                value['attempted'] not in ([], ['registration'], ['registration', 'authorization'])):
            raise ValueError('invalid preserved operation attempt provenance')
        registration = value['registration']
        if registration is None:
            if value['handle'] is not None or value['authorization'] is not None or value['attempted']:
                raise ValueError('original registration inputs missing')
            return
        if not isinstance(value['handle'], str) or not re.fullmatch(r'[0-9a-f]{32}', value['handle']):
            raise ValueError('invalid original handle')
        self._request_shape(registration)
        draft = registration['payload']
        if (registration['operation_id'] != self.registration_id or not isinstance(draft, dict)
                or draft.get('format') != 'lite-task-draft/1'):
            raise ValueError('original registration binding mismatch')
        request = request_checked(draft['request'], task_profile=self.task_profile)
        if (draft.get('task_profile') != self.task_profile
                or request != draft['request'] or not set(request['allowed_paths']) <= set(self.binding['allowed_paths'])
                or draft['context']['project_id'] != self.binding['project_id']
                or draft['context']['authority_revision'] != registration['expected_revision']
                or draft['work_package']['project_id'] != self.binding['project_id']
                or draft['work_package']['allowed_paths'] != request['allowed_paths']):
            raise ValueError('original draft differs from trusted fixture scope')
        if value['authorization'] is not None:
            self._authorization_shape(value['authorization'])
        elif 'authorization' in value['attempted']:
            raise ValueError('attempted authorization original inputs missing')

    @staticmethod
    def _request_shape(request):
        exact(request, ('operation_id', 'payload', 'expected_revision'))
        if (not isinstance(request['operation_id'], str)
                or not re.fullmatch(r'[A-Za-z0-9._:-]{1,128}', request['operation_id'])
                or type(request['expected_revision']) is not int or request['expected_revision'] < 0):
            raise ValueError('original operation identifier and exact revision required')

    def _authorization_shape(self, request):
        self._request_shape(request)
        payload = request['payload']
        exact(payload, FIELDS)
        draft = self.inputs['registration']['payload']
        wp = draft['work_package']
        if (request['operation_id'] == self.registration_id
                or payload['registration_operation_id'] != self.registration_id
                or payload['draft'] != draft or payload['work_package_sha256'] != fingerprint(wp)
                or type(payload['work_package_revision']) is not int
                or payload['work_package_revision'] != wp['revision']):
            raise ValueError('controller approval must bind the exact original draft and WP')

    def _persist(self, value):
        # Preserve attempted bytes even if a caller reports an unknown save outcome.
        self.inputs = copy.deepcopy(value)
        try:
            if self._preserve(copy.deepcopy(value)) is not True:
                raise ValueError('durable preservation was not explicitly confirmed')
        except Exception:
            self._blocked = True
            raise

    def _state(self):
        observed = self.store.inspect()
        state = observed['state']
        project = state['snapshot']['project']
        if (state['store_id'] != self.binding['store_id'] or project['id'] != self.binding['project_id']
                or project['profile'] != 'lite' or self.actor not in project['owner_principals']):
            raise ValueError('trusted fixture identity changed')
        return state, len(observed['consistency_errors'])

    def _receipt(self, state, name):
        original = self.inputs[name]
        if original is None:
            return None
        receipt = state['operations'].get(original['operation_id'])
        draft = self.inputs['registration']['payload']
        if name == 'authorization':
            registered = self._receipt(state, 'registration')
            if registered is None or original['expected_revision'] != registered['revision']:
                raise ValueError('restored original approval revision differs from registration receipt')
        if receipt is not None:
            action = self.register_action if name == 'registration' else self.authorize_action
            if name == 'registration':
                context = draft['context']
                expected_result = dict(wp_id=draft['work_package']['id'], state='planned',
                    draft_sha256=fingerprint(draft), baseline_sha=context['baseline_sha'],
                    source_context_sha256=fingerprint(context), execution_authorized=False, worker_started=False)
            else:
                request = original['payload']
                expected_result = dict(wp_id=draft['work_package']['id'],
                    authorization_ref=self.grant_prefix + fingerprint(dict(request=request, issuer=self.actor))[:24],
                    expires_at=request['expires_at'], state='planned', confirmed_risk='medium',
                    decision_ref=request['decision_ref'], registration_operation_id=self.registration_id,
                    worker_started=False, current_execution_admission='not_checked', project_budget_changed=False)
            if (receipt['action'] != action or receipt['actor'] != self.actor
                    or receipt['status'] != 'committed'
                    or receipt['intent'] != fingerprint(dict(action=action, payload=original['payload'], actor=self.actor))
                    or receipt['result'] != expected_result or name not in self.inputs['attempted']
                    or receipt['revision'] != original['expected_revision'] + 1):
                raise ValueError('original operation receipt conflict; reconcile without replacement')
        return receipt

    def _status(self):
        state, errors = self._state()
        original = self.inputs['registration']
        if original is None:
            if self.registration_id in state['operations']:
                raise ValueError('operation exists but original inputs are missing')
            return None
        draft = original['payload']
        registered = self._receipt(state, 'registration')
        authorized = self._receipt(state, 'authorization')
        wp = next((w for w in state['snapshot']['work_packages'] if w['id'] == draft['work_package']['id']), None)
        if (registered is None) != (wp is None):
            raise ValueError('task and original registration receipt disagree')
        grant = next((g for g in state['snapshot']['authorizations'] if wp and g['id'] == wp['authorization_ref']), None)
        reconcile = self._blocked or any(name in self.inputs['attempted'] and receipt is None
            for name, receipt in (('registration', registered), ('authorization', authorized)))
        return dict(format='lite-console-flow/1', source=self.source, **self.profile_fields, project_id=self.binding['project_id'],
            handle=self.inputs['handle'], wp_id=draft['work_package']['id'],
            goal=draft['request']['goal'], allowed_paths=copy.deepcopy(draft['request']['allowed_paths']),
            acceptance=copy.deepcopy(draft['request']['acceptance']),
            registration=dict(operation_id=original['operation_id'], status='committed' if registered else 'absent'),
            authorization=dict(input_available=self.inputs['authorization'] is not None,
                operation_id=self.inputs['authorization']['operation_id'] if self.inputs['authorization'] else None,
                receipt_status='committed' if authorized else 'absent',
                current_state=grant['state'] if grant else None, expires_at=grant['expires_at'] if grant else None),
            task_state=wp['state'] if wp else None, revision=state['revision'],
            consistency_error_count=errors, reconciliation_required=reconcile,
            writable_phase=('none' if reconcile or errors else 'register' if registered is None else
                            'authorize' if authorized is None and self.inputs['authorization'] is not None else 'none'),
            execution_admission='not_checked', worker_execution_supported=False)

    def _handle_checked(self, payload, confirmation=False):
        exact(payload, ('handle', 'confirm') if confirmation else ('handle',))
        if (self.inputs['handle'] is None or payload['handle'] != self.inputs['handle']
                or (confirmation and payload['confirm'] is not True)):
            raise ValueError('original handle and explicit confirmation required')

    def provide_authorization(self, *, handle, original_request):
        """TRUSTED CONTROLLER ONLY: retain an independently supplied original grant.

        Strings/hashes here do not authenticate Owner approval. The controller
        must verify its source, exact scope and budget before calling this method.
        No browser dispatcher exposes it. Store still validates the grant at use.
        """
        with self._lock:
            self._handle_checked(dict(handle=handle))
            if self._blocked:
                raise ValueError('input preservation outcome unknown; restore original bundle')
            self._authorization_shape(original_request)
            if self.inputs['authorization'] is not None and self.inputs['authorization'] != original_request:
                raise ValueError('original authorization inputs cannot be replaced')
            state, errors = self._state()
            registered = self._receipt(state, 'registration')
            if errors or registered is None:
                raise ValueError('consistent committed original registration required')
            if original_request['expected_revision'] != registered['revision']:
                raise ValueError('original approval revision must bind the registration receipt')
            value = copy.deepcopy(self.inputs)
            value['authorization'] = copy.deepcopy(original_request)
            self._persist(value)
            return self._status()

    def handle(self, action, payload):
        """Only these five actions may be wired to a separately secured transport.

        Errors propagate to the trusted controller. A transport must return fixed
        public error categories, never raw filesystem/Store exception contents.
        Status reads do not retry writes; historical receipts do not prove current
        execution admission. After any write error the controller must reconcile
        original inputs/receipts; this instance refuses further mutations.
        """
        with self._lock:
            if action == 'describe':
                exact(payload, ())
                return dict(format='lite-console-flow/1', source=self.source, **self.profile_fields,
                    project_id=self.binding['project_id'], allowed_paths=copy.deepcopy(self.binding['allowed_paths']),
                    handle=self.inputs['handle'], flow=self._status(), worker_execution=False,
                    **({'fixed_request': copy.deepcopy(NATIVE_REQUEST)} if self.task_profile else {}))
            if action == 'status':
                self._handle_checked(payload)
                return self._status()
            if action not in ('draft', 'register', 'authorize'):
                raise ValueError('unsupported console action')
            if self._blocked:
                raise ValueError('previous mutation outcome requires trusted reconciliation')
            if action == 'draft':
                request = request_checked(payload, task_profile=self.task_profile)
                if not set(request['allowed_paths']) <= set(self.binding['allowed_paths']):
                    raise ValueError('document path outside trusted fixture scope')
                if self.inputs['attempted'] or self.inputs['authorization'] is not None:
                    raise ValueError('draft is immutable after any write attempt')
                self._status()
                state, errors = self._state()
                if errors or self.registration_id in state['operations']:
                    raise ValueError('cannot replace draft with existing authority or operation')
                draft = plan_document_task(self.root, request, task_profile=self.task_profile)
                if draft['context']['project_id'] != self.binding['project_id']:
                    raise ValueError('draft project changed')
                value = copy.deepcopy(self.inputs)
                value.update(handle=uuid.uuid4().hex, registration=dict(operation_id=self.registration_id,
                    payload=draft, expected_revision=draft['context']['authority_revision']))
                self._persist(value)
                return self._status()
            self._handle_checked(payload, confirmation=True)
            name = 'registration' if action == 'register' else 'authorization'
            original = self.inputs[name]
            if original is None:
                raise ValueError('no independently supplied original authorization')
            # A duplicate confirmation observes the original receipt; it cannot
            # refresh an expiry or manufacture a new grant/operation.
            state, errors = self._state()
            if self._receipt(state, name) is not None:
                return self._status()
            if name in self.inputs['attempted']:
                raise ValueError('previous attempt has no receipt; trusted reconciliation required')
            if errors:
                raise ValueError('existing authority is inconsistent')
            try:
                attempted = copy.deepcopy(self.inputs)
                attempted['attempted'].append(name)
                self._persist(attempted)
                self.store.change(self.register_action if action == 'register' else self.authorize_action,
                    copy.deepcopy(original['payload']), self.actor, original['expected_revision'], original['operation_id'])
                return self._status()
            except Exception:
                self._blocked = True
                raise
