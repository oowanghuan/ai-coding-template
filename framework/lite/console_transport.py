"""Inactive, bounded HTTP dispatch for a separately admitted trusted bootstrap.

No sockets, server, filesystem reads, token generation or approval injection.
The caller generates a fresh 256-bit random capability (64 lowercase hex chars),
keeps it out of HTTP request URLs/logs/static assets, binds only the exact IPv4 loopback origin,
and supplies reviewed immutable resource bytes. Length is not proof of entropy.
Pass raw header pairs: collapsing duplicate headers before this boundary loses
security evidence. Bound request-line/header/body reads BEFORE buffering them;
reject unsupported framing before reading a body, and close every connection.

Returned bytes are not proof of delivery. After a response with the internal
mutation_possible flag, a failed write must call mark_delivery_unknown(), never
retry a controller action. The flag is wrapper metadata, not an HTTP field.
Preflight errors/static reads cannot poison mutation state by aborting delivery.
This in-memory latch
does not replace bootstrap fencing, durable original requests or restart recovery.
After transport uncertainty, read projections conservatively report reconciliation
and no writable phase; this is a transport restriction, not a Store mutation.
Construction and mark_delivery_unknown are trusted APIs, never browser actions.
"""
import hmac
import json
import re
import threading

from framework.lite.console_resources import validate_resources
from framework.lite.native_task import PROFILE, REQUEST, ARTIFACT

MAX_BODY = 128 * 1024
MAX_RESPONSE = 262144
RESOURCE_TYPES = {
    '/': 'text/html; charset=utf-8', '/index.html': 'text/html; charset=utf-8',
    '/app.js': 'text/javascript; charset=utf-8',
    '/model.js': 'text/javascript; charset=utf-8',
    '/demo.js': 'text/javascript; charset=utf-8',
    '/task-flow.js': 'text/javascript; charset=utf-8',
    '/local-bridge.js': 'text/javascript; charset=utf-8',
    '/styles.css': 'text/css; charset=utf-8',
    '/management.html': 'text/html; charset=utf-8',
    '/management.css': 'text/css; charset=utf-8',
    '/management.js': 'text/javascript; charset=utf-8',
    '/management-model.js': 'text/javascript; charset=utf-8',
    '/management-snapshot.js': 'text/javascript; charset=utf-8',
    '/management-proposal.js': 'text/javascript; charset=utf-8',
    '/management-current-snapshot.js': 'text/javascript; charset=utf-8',
    '/management-reconcile.js': 'text/javascript; charset=utf-8',
    '/management-receipt.js': 'text/javascript; charset=utf-8',
    '/management-receipt-data.js': 'text/javascript; charset=utf-8',
}
ACTIONS = frozenset(('describe', 'draft', 'register', 'authorize', 'status', 'quality-status',
                     'execution-status', 'execute-fixture', 'resource-status', 'native-status', 'execute-native', 'collect-native'))
READ_ACTIONS = frozenset(('describe', 'status', 'quality-status', 'execution-status', 'resource-status', 'native-status'))
SECURITY_HEADERS = {
    'Cache-Control': 'no-store', 'Pragma': 'no-cache',
    'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'same-origin', 'Cross-Origin-Resource-Policy': 'same-origin',
    'Cross-Origin-Opener-Policy': 'same-origin',
    'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; "
        "img-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'none'; frame-ancestors 'none'",
    'Connection': 'close',
}


def exact(value, fields):
    if type(value) is not dict or set(value) != set(fields.split()):
        raise ValueError('shape')


def text(value, *, nullable=False, limit=2048):
    if nullable and value is None:
        return
    if (type(value) is not str or not 0 < len(value) <= limit or '\x00' in value
            or any(0xD800 <= ord(char) <= 0xDFFF for char in value)):
        raise ValueError('text')


def strings(value, maximum=16):
    if type(value) is not list or not 1 <= len(value) <= maximum:
        raise ValueError('list')
    for item in value:
        text(item)


def acceptance(value):
    exact(value, 'positive negative')
    strings(value['positive']); strings(value['negative'])


def public_flow(value):
    """Accept only the existing public projection, never a raw controller object."""
    native = type(value) is dict and value.get('source') == 'native_task'
    if native and value.get('task_profile') != PROFILE: raise ValueError('native profile')
    exact(value, ('task_profile ' if native else '') + 'format source project_id handle wp_id goal allowed_paths acceptance '
        'registration authorization task_state revision consistency_error_count '
        'reconciliation_required writable_phase execution_admission worker_execution_supported')
    if (value['format'] != 'lite-console-flow/1' or value['source'] not in ('synthetic_fixture', 'native_task')
            or value['execution_admission'] != 'not_checked'
            or value['worker_execution_supported'] is not False
            or value['writable_phase'] not in ('none', 'register', 'authorize')):
        raise ValueError('unsupported projection')
    for field in ('project_id', 'handle', 'wp_id', 'goal'):
        text(value[field])
    strings(value['allowed_paths']); acceptance(value['acceptance'])
    text(value['task_state'], nullable=True)
    for field in ('revision', 'consistency_error_count'):
        if type(value[field]) is not int or not 0 <= value[field] <= 2**53 - 1:
            raise ValueError('integer')
    if type(value['reconciliation_required']) is not bool:
        raise ValueError('boolean')
    registration = value['registration']; exact(registration, 'operation_id status')
    text(registration['operation_id'])
    if registration['status'] not in ('absent', 'committed'):
        raise ValueError('receipt')
    grant = value['authorization']
    exact(grant, 'input_available operation_id receipt_status current_state expires_at')
    if type(grant['input_available']) is not bool or grant['receipt_status'] not in ('absent', 'committed'):
        raise ValueError('receipt')
    for field in ('operation_id', 'current_state', 'expires_at'):
        text(grant[field], nullable=True)


def public_result(action, value):
    if action in ('native-status', 'execute-native', 'collect-native'):
        public_native(value)
        return
    if action == 'resource-status':
        validate_resources(value)
        return
    if action in ('execution-status', 'execute-fixture'):
        public_execution(value)
        return
    if action == 'quality-status':
        public_quality(value)
        return
    if action != 'describe':
        public_flow(value)
        return
    native = type(value) is dict and value.get('source') == 'native_task'
    if native and (value.get('task_profile') != PROFILE or value.get('fixed_request') != REQUEST):
        raise ValueError('fixed native profile')
    exact(value, ('task_profile fixed_request ' if native else '') + 'format source project_id allowed_paths handle flow worker_execution')
    if (value['format'] != 'lite-console-flow/1' or value['source'] not in ('synthetic_fixture', 'native_task')
            or value['worker_execution'] is not False):
        raise ValueError('unsupported projection')
    text(value['project_id']); text(value['handle'], nullable=True)
    strings(value['allowed_paths'])
    if value['flow'] is not None:
        public_flow(value['flow'])


def public_quality(value):
    exact(value, 'format source project_id wp_id registration_operation_id submit_operation_id '
        'task_revision store_task_state stages counts engineering_acceptance authority_written provider_live')
    if (value['format'] != 'lite-console-quality/1' or value['source'] != 'synthetic_fixture'
            or value['engineering_acceptance'] != 'not_verified'
            or value['authority_written'] is not False or value['provider_live'] is not False):
        raise ValueError('quality projection')
    for field in ('project_id', 'wp_id', 'registration_operation_id', 'store_task_state'):
        text(value[field], limit=128)
    text(value['submit_operation_id'], nullable=True, limit=128)
    if type(value['task_revision']) is not int or not 0 <= value['task_revision'] <= 2**53 - 1:
        raise ValueError('quality revision')
    exact(value['stages'], 'export capsule plan collector gate')
    for item in value['stages'].values():
        exact(item, 'state reported_status verified reasons')
        if item['state'] not in ('missing', 'unverified', 'recorded', 'unknown') or item['verified'] is not False:
            raise ValueError('quality stage')
        if item['reported_status'] not in (None, 'exported', 'captured', 'prepared', 'complete', 'unknown', 'passed', 'failed', 'unverifiable'):
            raise ValueError('quality report status')
        if type(item['reasons']) is not list or not 1 <= len(item['reasons']) <= 16:
            raise ValueError('quality reasons')
        for reason in item['reasons']:
            if reason not in ('artifact_not_provided', 'binding_checks_only', 'independent_acceptance_not_verified',
                    'caller_pin_missing', 'binding_dependency_missing', 'collector_outcome_unknown',
                    'collector_source_not_unchanged', 'gate_not_rerun'):
                raise ValueError('quality reason')
    if value['counts'] is not None:
        exact(value['counts'], 'passed failed skipped not_run')
        if any(type(n) is not int or not 0 <= n <= 2**53 - 1 for n in value['counts'].values()):
            raise ValueError('quality counts')


def public_execution(value):
    exact(value, 'format source project_id handle wp_id configured stage reconciliation_required '
        'invocation_available can_execute delivery engineering_accepted provider_live execution_admission')
    if (value['format'] != 'lite-console-execution/1' or value['source'] != 'synthetic_fixture'
            or value['engineering_accepted'] is not False or value['provider_live'] is not False
            or value['execution_admission'] != 'not_asserted'
            or value['stage'] not in ('not_configured', 'ready', 'claimed', 'prepared', 'ran',
                                     'submitted', 'released', 'exported', 'blocked')):
        raise ValueError('execution projection')
    for key in ('project_id', 'wp_id'):
        text(value[key], limit=128)
    if type(value['handle']) is not str or not re.fullmatch('[0-9a-f]{32}', value['handle']):
        raise ValueError('execution handle')
    for key in ('configured', 'reconciliation_required', 'invocation_available', 'can_execute'):
        if type(value[key]) is not bool:
            raise ValueError('execution boolean')
    delivery = value['delivery']; exact(delivery, 'submitted exported sha256')
    if any(type(delivery[key]) is not bool for key in ('submitted', 'exported')):
        raise ValueError('delivery boolean')
    if delivery['sha256'] is not None and (type(delivery['sha256']) is not str or not re.fullmatch('[0-9a-f]{64}', delivery['sha256'])):
        raise ValueError('delivery fingerprint')
    if (delivery['exported'] and not delivery['submitted']) or (delivery['submitted'] and delivery['sha256'] is None):
        raise ValueError('delivery contradiction')
    if value['can_execute'] and (not value['configured'] or not value['invocation_available'] or value['reconciliation_required']):
        raise ValueError('execution contradiction')
    if value['can_execute'] and value['stage'] in ('not_configured', 'blocked', 'exported'):
        raise ValueError('terminal or blocked execution')
    if value['stage'] == 'exported' and not delivery['exported']:
        raise ValueError('export contradiction')


def public_native(value):
    exact(value, 'format source task_profile project_id handle wp_id operation_id configured stage '
        'can_execute can_collect reconciliation_required invocation_available execution_admission '
        'process delivery checks engineering_accepted')
    if (value['format'] != 'lite-console-native/1' or value['source'] != 'native_task'
            or value['task_profile'] != PROFILE or value['execution_admission'] != 'not_asserted'
            or value['engineering_accepted'] is not False or value['stage'] not in (
                'not_configured','ready','running','result_available','check_ready','checking','completion_ready','observed','submitted','failed','blocked')):
        raise ValueError('native projection')
    text(value['project_id'], limit=128); text(value['wp_id'], nullable=True, limit=128)
    text(value['operation_id'], nullable=True, limit=128)
    if ((value['configured'] and value['operation_id'] is None)
            or (value['stage']=='not_configured' and value['operation_id'] is not None)):
        raise ValueError('native original operation')
    if type(value['handle']) is not str or not re.fullmatch('[0-9a-f]{32}',value['handle']):
        raise ValueError('native handle')
    for key in ('configured','can_execute','can_collect','reconciliation_required','invocation_available'):
        if type(value[key]) is not bool: raise ValueError('native boolean')
    exact(value['process'], 'state exit_code')
    if value['process']['state'] not in ('not_started','running','exited','unknown','failed'):
        raise ValueError('native process')
    code=value['process']['exit_code']
    if code is not None and (type(code) is not int or not -255 <= code <= 255):
        raise ValueError('native exit')
    exact(value['delivery'], 'artifact observed submitted sha256')
    delivery=value['delivery']
    if (delivery['artifact'] != ARTIFACT or type(delivery['observed']) is not bool
            or type(delivery['submitted']) is not bool): raise ValueError('native delivery')
    if delivery['sha256'] is not None and (type(delivery['sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',delivery['sha256'])):
        raise ValueError('native digest')
    if (delivery['observed'] != (delivery['sha256'] is not None)
            or (value['stage']=='submitted' and not delivery['submitted'])
            or (delivery['submitted'] and not delivery['observed'])):
        raise ValueError('native delivery contradiction')
    exact(value['checks'], 'status passed total')
    checks=value['checks']
    if checks['status'] not in ('missing','passed','failed','unverified') or any(
            type(checks[k]) is not int or not 0 <= checks[k] <= 6 for k in ('passed','total')):
        raise ValueError('native check')
    if (checks['total'] not in (0,6) or checks['passed'] > checks['total']
            or (checks['status']=='passed' and (checks['passed'],checks['total']) != (6,6))
            or (checks['status']=='missing' and (checks['passed'],checks['total']) != (0,0))
            or (checks['status']=='failed' and not (checks['total']==6 and checks['passed']<6))):
        raise ValueError('native check count')
    completion_ready=(value['stage']=='completion_ready' and value['reconciliation_required'] is True
        and value['process']==dict(state='exited',exit_code=0) and checks==dict(status='passed',passed=6,total=6)
        and delivery['observed'] is True and delivery['submitted'] is False and not value['can_execute'])
    if value['stage']=='completion_ready' and not completion_ready:
        raise ValueError('native completion request contradicts original facts')
    check_ready=(value['stage']=='check_ready' and value['reconciliation_required'] is True
        and value['process']==dict(state='exited',exit_code=0) and checks==dict(status='missing',passed=0,total=0)
        and not delivery['submitted'] and not value['can_execute'])
    if value['stage']=='check_ready' and not check_ready:
        raise ValueError('native checker request contradicts original facts')
    if value['stage']=='checking' and (value['process']!=dict(state='exited',exit_code=0)
            or value['can_execute'] or value['can_collect'] or not value['reconciliation_required']
            or delivery['submitted'] or checks!=dict(status='missing',passed=0,total=0)):
        raise ValueError('native checking projection contradicts original facts')
    if (value['can_execute'] or value['can_collect']) and (not value['configured']
            or not value['invocation_available'] or (value['reconciliation_required'] and not (completion_ready or check_ready))):
        raise ValueError('native writable contradiction')
    if (value['can_execute'] and (value['stage']!='ready' or value['process']['state']!='not_started'
            or value['delivery']['observed'])
            or value['can_collect'] and value['stage'] not in ('running','result_available','check_ready','completion_ready','observed')
            or value['process']['state']=='unknown' and (value['can_execute'] or value['can_collect']
                or not value['reconciliation_required'])):
        raise ValueError('native stage contradiction')


def pairs_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate key')
        value[key] = item
    return value


def no_number(_):
    raise ValueError('non-integer number')


def request_payload(action, payload):
    if action in ('describe', 'resource-status'):
        exact(payload, '')
    elif action == 'draft':
        exact(payload, 'goal allowed_paths acceptance')
        text(payload['goal']); strings(payload['allowed_paths']); acceptance(payload['acceptance'])
    else:
        exact(payload, 'handle' if action in ('status', 'quality-status', 'execution-status', 'native-status') else 'handle confirm')
        if type(payload['handle']) is not str or not re.fullmatch('[0-9a-f]{32}', payload['handle']):
            raise ValueError('handle')
        if action not in ('status', 'quality-status', 'execution-status', 'native-status') and payload['confirm'] is not True:
            raise ValueError('confirmation')


class ConsoleTransport:
    def __init__(self, *, controller, origin, capability, resources):
        match = re.fullmatch(r'http://127\.0\.0\.1:([1-9][0-9]{0,4})', origin) if type(origin) is str else None
        if match is None or int(match[1]) > 65535:
            raise ValueError('fixed nonzero IPv4 loopback origin required')
        if type(capability) is not str or not re.fullmatch('[0-9a-f]{64}', capability):
            raise ValueError('trusted random 256-bit hex capability required')
        if not callable(getattr(controller, 'handle', None)):
            raise ValueError('trusted controller handle required')
        if (type(resources) is not dict or not resources or set(resources) - set(RESOURCE_TYPES)
                or any(type(data) is not bytes or len(data) > 2 * 1024 * 1024 for data in resources.values())
                or sum(map(len, resources.values())) > 8 * 1024 * 1024):
            raise ValueError('bounded fixed static resources required')
        # Static assets cannot be a capability distribution/bootstrap endpoint.
        if any(capability.encode('ascii') in data for data in resources.values()):
            raise ValueError('capability in static resource')
        self._controller = controller
        self._origin = origin
        self._host = origin[len('http://'):]
        self._authorization = ('Bearer ' + capability).encode('ascii')
        self._capability = capability.encode('ascii')
        self._resources = dict(resources)
        self._blocked = False
        self._lock = threading.RLock()

    @staticmethod
    def _response(status, body, content_type='application/json; charset=utf-8', *, mutation_possible=False):
        headers = dict(SECURITY_HEADERS, **{'Content-Type': content_type, 'Content-Length': str(len(body))})
        return dict(status=status, headers=headers, body=body, mutation_possible=mutation_possible)

    def _error(self, status, category, reconcile=False, *, mutation_possible=False):
        body = json.dumps(dict(ok=False, error=category, reconciliation_required=reconcile),
                          separators=(',', ':')).encode('ascii')
        return self._response(status, body, mutation_possible=mutation_possible)

    def mark_delivery_unknown(self):
        """Trusted wrapper calls on output failure; no retry or new operation."""
        with self._lock:
            self._blocked = True

    def handle_request(self, method, target, headers, body):
        """Return status/headers/body and internal mutation_possible metadata.

        Headers MUST preserve duplicates. Never send metadata as an HTTP field.
        """
        with self._lock:
            try:
                if type(method) is not str or type(target) is not str or len(target) > 256 or type(body) is not bytes:
                    raise ValueError('request')
                if type(headers) not in (list, tuple) or len(headers) > 64:
                    raise ValueError('headers')
                parsed = {}; total = 0
                for pair in headers:
                    if type(pair) not in (list, tuple) or len(pair) != 2:
                        raise ValueError('header pair')
                    key, value = pair
                    if (type(key) is not str or type(value) is not str
                            or not re.fullmatch(r'[A-Za-z0-9-]{1,64}', key)
                            or any(ord(c) < 32 or ord(c) > 126 for c in value)
                            or key.lower() in parsed):
                        raise ValueError('header')
                    total += len(key) + len(value)
                    if total > 16384:
                        raise ValueError('headers too large')
                    parsed[key.lower()] = value
                if parsed.get('host') != self._host:
                    return self._error(403, 'request_denied')
                if ('origin' in parsed and parsed['origin'] != self._origin
                        or parsed.get('sec-fetch-site') not in (None, 'none', 'same-origin')):
                    return self._error(403, 'request_denied')
                if any(key in parsed for key in ('transfer-encoding', 'content-encoding', 'expect')):
                    raise ValueError('unsupported framing')
                if len(body) > MAX_BODY:
                    return self._error(413, 'request_too_large')
                if method == 'GET':
                    if body or parsed.get('content-length') not in (None, '0'):
                        raise ValueError('GET body')
                    if target not in self._resources:
                        return self._error(404, 'not_found')
                    return self._response(200, self._resources[target], RESOURCE_TYPES[target])
                if method != 'POST':
                    return self._error(405, 'method_not_allowed')
                if target != '/api/flow':
                    return self._error(404, 'not_found')
                if parsed.get('origin') != self._origin:
                    return self._error(403, 'request_denied')
                if not hmac.compare_digest(parsed.get('authorization', '').encode('ascii'), self._authorization):
                    return self._error(403, 'request_denied')
                if parsed.get('content-type') not in ('application/json', 'application/json; charset=utf-8'):
                    return self._error(415, 'unsupported_media_type')
                if parsed.get('content-length') != str(len(body)):
                    raise ValueError('exact length required')
                envelope = json.loads(body.decode('utf-8'), object_pairs_hook=pairs_object,
                                      parse_constant=no_number, parse_float=no_number)
                exact(envelope, 'action payload')
                action = envelope['action']; payload = envelope['payload']
                if type(action) is not str or action not in ACTIONS:
                    raise ValueError('action')
                request_payload(action, payload)
            except (ValueError, TypeError, RecursionError):
                return self._error(400, 'invalid_request')
            if self._blocked and action not in READ_ACTIONS:
                return self._error(409, 'reconciliation_required', True)
            mutation_possible = action not in READ_ACTIONS
            try:
                # Exactly one call; after entering it even an exception may hide a write.
                result = self._controller.handle(action, payload)
                public_result(action, result)
                # Detach the projection before adding the transport-only restriction.
                result = json.loads(json.dumps(result, ensure_ascii=True, allow_nan=False))
                public_result(action, result)
                if self._blocked and action in ('native-status', 'execute-native', 'collect-native'):
                    result.update(reconciliation_required=True, can_execute=False, can_collect=False)
                elif self._blocked and action in ('execution-status', 'execute-fixture'):
                    result['reconciliation_required'] = True
                    result['can_execute'] = False
                elif self._blocked and action not in ('quality-status', 'resource-status'):
                    view = result['flow'] if action == 'describe' else result
                    if view is not None:
                        view['reconciliation_required'] = True
                        view['writable_phase'] = 'none'
                response = json.dumps(dict(ok=True, result=result), ensure_ascii=True,
                                      allow_nan=False, separators=(',', ':')).encode('ascii')
                if len(response) > MAX_RESPONSE or self._capability in response:
                    raise ValueError('unsafe response')
                # Validate the actual output bytes as well; a mutable controller
                # result must not acquire private fields between check and encode.
                public_result(action, json.loads(response)['result'])
                return self._response(200, response, mutation_possible=mutation_possible)
            except Exception:
                if action == 'resource-status':
                    return self._error(409, 'resource_observation_unavailable')
                if action in ('quality-status', 'execution-status', 'native-status'):
                    # Failed read cannot clear or create a mutation outcome.
                    return self._error(409, 'quality_observation_unavailable' if action == 'quality-status' else 'execution_observation_unavailable')
                self._blocked = True
                return self._error(409, 'reconciliation_required', True, mutation_possible=mutation_possible)
