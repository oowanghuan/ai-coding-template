"""SOURCE ONLY: three bounded browser/Store finite-approval fixture cases.

Run only after exact external container review, via the fixed preflight/runpy
entry. No host execution, providers, workers, execution callbacks, clock mocks,
request interception or invented approval endpoint. The original trusted test
fixture supplies synthetic approval; the page sends only handle + confirmation.
The existing registration harness remains unchanged and provides lifecycle tools.
This is finite synthetic approval evidence, not engineering acceptance or native
execution admission. A recorded granted state is not a current execution permit.
"""
import asyncio
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time


SOURCE = Path('/input/source')
APPROVAL_ORIGIN = 'http://127.0.0.1:18843'
RESTART_ORIGIN = 'http://127.0.0.1:18845'
EXPIRED_ORIGIN = 'http://127.0.0.1:18846'
CASES = ('native_ui_original_finite_authorization', 'clean_restart_without_regrant',
         'expired_original_authorization_refused')
# Assigned only after the fixed isolated entry check, never imported on the host.
support = None


def _check(condition):
    if not condition:
        raise AssertionError('fixed approval journey assertion failed')


def _records(fixture):
    rows = {path.name: path.read_bytes() for path in fixture.artifacts.iterdir()}
    _check(len(rows) <= 12)
    _check(all(name in ('binding.json', 'head.json', 'lifecycle.lock') or
               re.fullmatch(r'request-[0-9]{8}\.json', name) for name in rows))
    return rows


def _evidence(case, fixture, before, original, *, verified):
    raw = fixture.state_path.read_bytes()
    state = json.loads(raw)
    request = original['inputs']['authorization'] if original else None
    receipt = state['operations'].get(request['operation_id']) if request else None
    support._emit(dict(format='v4-browser-approval-evidence/1', case=case,
        verified=verified, before_state=support._raw_record(before),
        state=support._raw_record(raw), provenance=original,
        authorization_request=request, authorization_receipt=receipt,
        grants=state['snapshot']['authorizations'],
        request_chain={name: support._raw_record(data) for name, data in _records(fixture).items()
                       if name != 'lifecycle.lock'}), 768 * 1024)


@contextmanager
def _controller(fixture, lifecycle, *, fresh):
    from framework.lite.console_bootstrap import ConsoleBootstrap
    controller = ConsoleBootstrap(root=fixture.root, project_id=fixture.project,
        actor='fixture-owner', allowed_paths=['docs/welcome.md'],
        bootstrap_id='fixture-durable-console', artifact_root=fixture.artifacts, fresh=fresh)
    lifecycle['bootstraps_opened'] += 1
    try:
        yield controller
    finally:
        controller.close()
        lifecycle['bootstraps_closed'] += 1


def _native_action(response, origin, action):
    request = response.request
    if response.url != origin + '/api/flow' or request.method != 'POST':
        return False
    try:
        return json.loads(request.post_data).get('action') == action
    except (TypeError, ValueError, AttributeError):
        return False


async def _request_observation(response, *, origin, handle, action, status):
    # Never export request headers/capability; this is the actual native request.
    request = response.request
    _check(response.status == status)
    _check(await request.header_value('origin') == origin)
    expected = dict(action=action, payload=dict(handle=handle))
    if action == 'authorize':
        expected['payload']['confirm'] = True
    _check(json.loads(request.post_data) == expected)
    return dict(action=action, method=request.method, origin=origin, http_status=response.status,
                payload_fields=sorted(expected['payload']), payload_matches_original_handle=True)


class _AuthorizationResponseObserver:
    """Read one actual authorize result; return the original object unchanged."""
    def __init__(self, transport, observations):
        self.transport = transport
        self.observations = observations

    def handle_request(self, method, target, headers, body):
        result = self.transport.handle_request(method, target, headers, body)
        if method == 'POST' and target == '/api/flow' and len(body) <= 128 * 1024:
            try:
                request = json.loads(body)
            except (ValueError, UnicodeError):
                request = None
            if isinstance(request, dict) and request.get('action') == 'authorize':
                payload = request.get('payload')
                handle = payload.get('handle') if isinstance(payload, dict) else None
                valid_handle = isinstance(handle, str) and re.fullmatch('[0-9a-f]{32}', handle)
                expected = dict(ok=False, error='reconciliation_required', reconciliation_required=True)
                expected_raw = json.dumps(expected, separators=(',', ':')).encode('ascii')
                # Only this exact fixed public error body is exportable. Never
                # reflect another response, request payload, header or exception.
                # Two rows suffice to fail exact-one; later calls cannot turn
                # that failure back into success or grow diagnostic memory.
                if len(self.observations) < 2:
                    self.observations.append(dict(
                        request_handle=handle if valid_handle else None,
                        request_matches_confirm_shape=request == dict(action='authorize', payload=dict(handle=handle, confirm=True)),
                        http_status=result['status'], public_error=expected if result['body'] == expected_raw else None,
                        response_sha256=support._digest(result['body']),
                        response_bytes=support._raw_record(result['body']) if result['body'] == expected_raw else None))
        return result

    def mark_delivery_unknown(self):
        return self.transport.mark_delivery_unknown()


async def _expired_browser_phase(playwright, controller, fixture, resources,
                                  lifecycle, seen, stage, exercise, result):
    """Approval-only serving instrumentation; old tested helper stays unchanged."""
    from framework.lite.console_server import open_console_server
    capability = secrets.token_hex(32)
    observed = support._ObservedController(controller, fixture.state_path)
    observed.authorization_responses = []
    result['expired_original_transport'] = observed.authorization_responses
    with open_console_server(controller=observed, origin=EXPIRED_ORIGIN,
                             capability=capability, resources=resources) as server:
        server.transport = _AuthorizationResponseObserver(server.transport, observed.authorization_responses)
        with support._serving(server, lifecycle):
            browser = await playwright.chromium.launch(headless=True, chromium_sandbox=False, timeout=20000)
            result['browser_execution'] = True
            lifecycle['browsers_started'] += 1
            seen.update(support._owned_children())
            try:
                browser_version = browser.version
                _check(isinstance(browser_version, str) and len(browser_version) <= 64)
                result['browser_version'] = browser_version
                context = await browser.new_context(service_workers='block', viewport=dict(width=1280, height=900))
                try:
                    def response_seen(response):
                        if response.url.startswith(EXPIRED_ORIGIN + '/'):
                            result['http_execution'] = True
                    context.on('response', response_seen)
                    context.set_default_timeout(10000)
                    context.set_default_navigation_timeout(10000)
                    page = await context.new_page()
                    await exercise(page, context, observed, capability, stage)
                    seen.update(support._owned_children())
                finally:
                    await context.close()
            finally:
                await browser.close()
                lifecycle['browsers_closed'] += 1


def _check_success(fixture, controller, request, before):
    from framework.local.storage import fingerprint
    state = fixture.store.inspect()['state']
    original = controller.original_provenance()
    inputs = original['inputs']
    registered = state['operations'][inputs['registration']['operation_id']]
    operation = request['operation_id']
    receipt = state['operations'][operation]
    payload = request['payload']
    draft = payload['draft']
    wp_id = draft['work_package']['id']
    grant_id = 'auth-document-' + fingerprint(dict(request=payload, issuer='fixture-owner'))[:24]
    expected_grant = dict(id=grant_id, issuer='fixture-owner', decision_ref=payload['decision_ref'],
        wp_refs=[wp_id], role_refs=[draft['work_package']['accountable_role']],
        environment_refs=[fixture.host], allowed_paths=['docs/welcome.md'],
        external_effects=[], state='granted', expires_at=payload['expires_at'])
    _check(inputs['authorization'] == request)
    _check(inputs['attempted'] == ['registration', 'authorization'])
    _check(request['expected_revision'] == registered['revision'] == before['revision'])
    _check(state['revision'] == receipt['revision'] == before['revision'] + 1)
    _check(set(state['operations']) - set(before['operations']) == {operation})
    _check(receipt['action'] == 'authorize-document-task' and receipt['actor'] == 'fixture-owner')
    _check(receipt['status'] == 'committed')
    _check(receipt['intent'] == fingerprint(dict(action='authorize-document-task', payload=payload, actor='fixture-owner')))
    _check(receipt['result'] == dict(wp_id=wp_id, authorization_ref=grant_id,
        expires_at=payload['expires_at'], state='planned', confirmed_risk='medium',
        decision_ref=payload['decision_ref'], registration_operation_id=payload['registration_operation_id'],
        worker_started=False, current_execution_admission='not_checked', project_budget_changed=False))
    _check(before['snapshot']['authorizations'] == [])
    _check(state['snapshot']['authorizations'] == [expected_grant])
    wp = next(item for item in state['snapshot']['work_packages'] if item['id'] == wp_id)
    expected_wp = dict(draft['work_package'], authorization_ref=grant_id,
                       blocking_conditions=[], revision=draft['work_package']['revision'] + 1)
    _check(wp == expected_wp and wp['state'] == 'planned')
    _check(state['snapshot']['project']['budget'] == before['snapshot']['project']['budget'] == 'available')
    _check(state['snapshot']['assignments'] == [] and state['deliveries'] == {} and state['workspaces'] == {})
    _check(state['snapshot']['workers'] == [] and state['snapshot']['sessions'] == [])
    _check(not fixture.store.inspect()['consistency_errors'])
    _check((fixture.root / 'docs/welcome.md').read_bytes() == b'Original welcome\n')
    return original


async def _reap_children(seen, lifecycle):
    deadline = time.monotonic() + 5
    while True:
        if os.getpid() == 1:
            for _ in range(256):
                try:
                    reaped, _ = os.waitpid(-1, os.WNOHANG)
                except ChildProcessError:
                    break
                if reaped == 0:
                    break
                lifecycle['reaped_exited_children'] += 1
        rows = support._processes()
        survivors = [pid for pid, start in seen.items() if pid in rows and rows[pid][1] == start]
        if not survivors and not support._owned_children():
            break
        _check(time.monotonic() < deadline)
        await asyncio.sleep(0.1)
    lifecycle['observed_child_count'] = len(seen)
    lifecycle['observed_children_gone'] = True


async def _journey(result, stage):
    from playwright.async_api import async_playwright
    from test_bootstrap import ConsoleBootstrapTests
    from browser_handshake_cases import first_binding_with_browser_generated_origin
    from browser_fixture_journey import (draft_and_register_fixed_document,
        confirm_previously_supplied_authorization, _click)
    from framework.lite.console_server import console_resources

    lifecycle = result['lifecycle']
    seen = {}
    fixtures = []
    finished = False
    _check(not support._owned_children())
    result['playwright_version'] = version('playwright')
    Path('/tmp/home').mkdir(mode=0o700, exist_ok=True)
    resources = console_resources(SOURCE / 'apps/resource-console')
    try:
        stage[0] = 'fixture_setup'
        fixture = ConsoleBootstrapTests(methodName='runTest')
        fixtures.append(fixture)
        fixture.setUp()
        async with async_playwright() as playwright:
            with _controller(fixture, lifecycle, fresh=True) as controller:
                stage[0] = CASES[0]

                async def approve(page, context, observed, capability, current):
                    await first_binding_with_browser_generated_origin(page, origin=APPROVAL_ORIGIN, capability=capability)
                    registered = await draft_and_register_fixed_document(page, origin=APPROVAL_ORIGIN)
                    _check(observed.draft_unchanged is True)
                    before_raw = fixture.state_path.read_bytes()
                    before = json.loads(before_raw)
                    # One original finite request, supplied solely by trusted fixture.
                    request = fixture.request(controller)
                    controller.provide_authorization(handle=registered['handle'], original_request=request)
                    _check(fixture.state_path.read_bytes() == before_raw)
                    async with page.expect_response(lambda r: _native_action(r, APPROVAL_ORIGIN, 'authorize')) as pending:
                        await confirm_previously_supplied_authorization(page, origin=APPROVAL_ORIGIN,
                            handle=registered['handle'], operation_id=request['operation_id'])
                    response = await pending.value
                    observation = await _request_observation(response, origin=APPROVAL_ORIGIN,
                        handle=registered['handle'], action='authorize', status=200)
                    _check(observed.actions == ['describe', 'draft', 'register', 'status', 'authorize'])
                    original = _check_success(fixture, controller, request, before)
                    result['authorization_created'] = True
                    _evidence(CASES[0], fixture, before_raw, original, verified=True)
                    _check(await page.locator('#flow-authorize').is_disabled())
                    _check(await page.locator('#flow-execute').is_disabled())
                    result['cases'].append(dict(case=CASES[0], passed=True, native_request=observation))

                await support._browser_phase(playwright, controller, fixture.state_path, resources,
                    lifecycle, seen, stage, approve, result, origin=APPROVAL_ORIGIN)
                original = controller.original_provenance()
                approved_raw = fixture.state_path.read_bytes()
                record_bytes = _records(fixture)
                handle = original['inputs']['handle']
                original_request = original['inputs']['authorization']
            _check(lifecycle['browsers_closed'] == 1 and lifecycle['threads_joined'] == 1)
            stage[0] = CASES[1]
            with _controller(fixture, lifecycle, fresh=False) as restored:
                _check(restored.original_provenance() == original)

                async def reopened(page, context, observed, capability, current):
                    await first_binding_with_browser_generated_origin(page, origin=RESTART_ORIGIN, capability=capability)
                    await page.locator('[data-tab="task-flow"]').click()
                    async with page.expect_response(lambda r: _native_action(r, RESTART_ORIGIN, 'status')) as pending:
                        status = await _click(page, RESTART_ORIGIN, 'flow-refresh', 'status')
                    observation = await _request_observation(await pending.value, origin=RESTART_ORIGIN,
                        handle=handle, action='status', status=200)
                    _check(status['handle'] == handle)
                    _check(status['authorization']['operation_id'] == original_request['operation_id'])
                    _check(status['authorization']['receipt_status'] == 'committed')
                    _check(status['authorization']['expires_at'] == original_request['payload']['expires_at'])
                    _check(status['worker_execution_supported'] is False)
                    _check(status['reconciliation_required'] is False)
                    _check(observed.actions == ['describe', 'status'])
                    _check(await page.locator('#flow-authorize').is_disabled())
                    _check(await page.locator('#flow-execute').is_disabled())
                    result['restart_native_request'] = observation

                await support._browser_phase(playwright, restored, fixture.state_path, resources,
                    lifecycle, seen, stage, reopened, result, origin=RESTART_ORIGIN)
                _check(restored.original_provenance() == original)
                _check(fixture.state_path.read_bytes() == approved_raw)
                _check(_records(fixture) == record_bytes)
                _evidence(CASES[1], fixture, approved_raw, restored.original_provenance(), verified=True)
            result['cases'].append(dict(case=CASES[1], passed=True, renewal=False))

            stage[0] = CASES[2]
            expired = ConsoleBootstrapTests(methodName='runTest')
            fixtures.append(expired)
            expired.setUp()
            with _controller(expired, lifecycle, fresh=True) as controller:
                retained = {}

                async def reject(page, context, observed, capability, current):
                    await first_binding_with_browser_generated_origin(page, origin=EXPIRED_ORIGIN, capability=capability)
                    registered = await draft_and_register_fixed_document(page, origin=EXPIRED_ORIGIN)
                    before_raw = expired.state_path.read_bytes()
                    request = expired.request(controller)
                    # Construct already-expired original input BEFORE preservation;
                    # real Store clock validates it. No sleep/time mocking/renewal.
                    request['payload']['expires_at'] = (datetime.now(timezone.utc) - timedelta(seconds=60)).strftime('%Y-%m-%dT%H:%M:%SZ')
                    expired_at = request['payload']['expires_at']
                    controller.provide_authorization(handle=registered['handle'], original_request=request)
                    _check(expired.state_path.read_bytes() == before_raw)
                    before_records = _records(expired)
                    status = await _click(page, EXPIRED_ORIGIN, 'flow-refresh', 'status')
                    _check(status['authorization']['input_available'] is True)
                    async with page.expect_response(lambda r: _native_action(r, EXPIRED_ORIGIN, 'authorize')) as pending:
                        await page.locator('#flow-authorize').click()
                    response = await pending.value
                    observation = await _request_observation(response, origin=EXPIRED_ORIGIN,
                        handle=registered['handle'], action='authorize', status=409)
                    # The real bridge rejects non-200 before reading and aborts
                    # its fetch. DevTools body availability is not an acceptance
                    # requirement; retain original transport bytes independently.
                    original_responses = observed.authorization_responses
                    result['expired_original_transport'] = list(original_responses)
                    _check(len(original_responses) == 1)
                    recorded = original_responses[0]
                    _check(recorded['http_status'] == 409 and recorded['request_handle'] == registered['handle'])
                    _check(recorded['request_matches_confirm_shape'] is True)
                    _check(recorded['public_error'] == dict(ok=False, error='reconciliation_required', reconciliation_required=True))
                    _check(recorded['response_bytes'] is not None)
                    await page.wait_for_function("!document.getElementById('flow-refresh').disabled && document.getElementById('flow-message').textContent.startsWith('未取得可核验结果')")
                    _check(observed.actions == ['describe', 'draft', 'register', 'status', 'authorize'])
                    _check(expired.state_path.read_bytes() == before_raw)
                    state = expired.store.inspect()['state']
                    _check(request['operation_id'] not in state['operations'])
                    _check(state['snapshot']['authorizations'] == [] and state['snapshot']['assignments'] == [])
                    _check(state['snapshot']['workers'] == [] and state['snapshot']['sessions'] == [])
                    _check(state['deliveries'] == {} and state['workspaces'] == {})
                    failed_original = controller.original_provenance()
                    _check(failed_original['inputs']['authorization'] == request)
                    _check(failed_original['inputs']['handle'] == registered['handle'])
                    _check(failed_original['inputs']['attempted'] == ['registration', 'authorization'])
                    for name, raw in before_records.items():
                        if name != 'head.json':
                            _check(_records(expired)[name] == raw)
                    _check(len(_records(expired)) == len(before_records) + 1)
                    # Actual native read does not clear the transport/flow latch.
                    async with page.expect_response(lambda r: _native_action(r, EXPIRED_ORIGIN, 'status')) as pending:
                        await page.locator('#flow-refresh').click()
                    read_response = await pending.value
                    await _request_observation(read_response, origin=EXPIRED_ORIGIN,
                        handle=registered['handle'], action='status', status=200)
                    read = (await read_response.json())['result']
                    _check(read['handle'] == registered['handle'] and read['reconciliation_required'] is True)
                    _check(read['writable_phase'] == 'none' and read['authorization']['receipt_status'] == 'absent')
                    await page.wait_for_function("!document.getElementById('flow-refresh').disabled && document.getElementById('flow-message').textContent.startsWith('已读取原操作')")
                    _check(expired.state_path.read_bytes() == before_raw)
                    _check(controller.original_provenance() == failed_original)
                    _check(observed.actions == ['describe', 'draft', 'register', 'status', 'authorize', 'status'])
                    _check(await page.locator('#flow-authorize').is_disabled())
                    _check(await page.locator('#flow-execute').is_disabled())
                    retained.update(original=failed_original, before=before_raw, records=_records(expired),
                                    request=request, handle=registered['handle'])
                    result['expired_native_request'] = observation
                    result['expired_original_expires_at'] = expired_at
                    result['expired_response_observed_at'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
                    _evidence(CASES[2], expired, before_raw, failed_original, verified=True)

                await _expired_browser_phase(playwright, controller, expired, resources,
                    lifecycle, seen, stage, reject, result)
            # Same failure case, no fourth browser or service: original attempt
            # remains sticky after a normal read-only bootstrap reopen.
            with _controller(expired, lifecycle, fresh=False) as restored:
                _check(restored.original_provenance() == retained['original'])
                status = restored.handle('status', dict(handle=retained['handle']))
                _check(status['reconciliation_required'] is True and status['writable_phase'] == 'none')
                _check(expired.state_path.read_bytes() == retained['before'])
                _check(_records(expired) == retained['records'])
                _evidence('expired_original_reopened_read_only', expired, retained['before'],
                          restored.original_provenance(), verified=True)
            result['cases'].append(dict(case=CASES[2], passed=True, authorization_created=False,
                                       attempted_original_preserved=True))

        stage[0] = 'cleanup'
        await _reap_children(seen, lifecycle)
        _check(lifecycle['browsers_started'] == lifecycle['browsers_closed'] == 3)
        _check(lifecycle['threads_started'] == lifecycle['threads_joined'] == 3)
        _check(lifecycle['bootstraps_opened'] == lifecycle['bootstraps_closed'] == 4)
        finished = True
    finally:
        # Preserve actual authority observation even if a later assertion fails;
        # a failed test cannot turn an already-committed synthetic grant to false.
        try:
            grants_seen = []
            for item in fixtures:
                path = getattr(item, 'state_path', None)
                if path is not None and path.exists():
                    grants_seen.extend(json.loads(path.read_bytes())['snapshot']['authorizations'])
            result['authorization_created'] = bool(grants_seen)
        except Exception:
            result['authorization_created'] = None
        if not finished:
            for fixture in fixtures:
                try:
                    support._failure_evidence(fixture, stage[0])
                except BaseException:
                    result['failure_evidence_unavailable'] = True
        cleanup_ok = True
        for fixture in reversed(fixtures):
            cleanup_ok = fixture.doCleanups() and cleanup_ok
        _check(cleanup_ok)
    result['cleanup_confirmed'] = True


def main():
    global support
    result = dict(format='v4-browser-approval-journey/1', cases=[], passed=0, failed=0,
        source_scope='finite_synthetic_approval_clean_restart_expiry_refusal',
        chromium_inner_sandbox_enabled=False, browser_execution=False, http_execution=False,
        cleanup_confirmed=False, authorization_created=False, worker_execution=False,
        provider_live=False, engineering_accepted=False, execution_admission='not_asserted',
        expiry_scope='already_expired_before_confirmation_not_cross_validation_window',
        recovery_scope='normal_clean_restart_only',
        lifecycle=dict(threads_started=0, threads_joined=0, browsers_started=0,
            browsers_closed=0, bootstraps_opened=0, bootstraps_closed=0,
            observed_children_gone=False, observed_child_count=0, reaped_exited_children=0))
    stage = ['entry']
    try:
        _check(sys.platform == 'linux' and sys.flags.isolated and sys.flags.dont_write_bytecode)
        _check(len(sys.argv) == 2 and sys.argv[0] == '/input/browser-harness.py'
               and re.fullmatch('[0-9a-f]{64}', sys.argv[1]) is not None)
        _check(SOURCE.is_dir())
        sys.path[:0] = [str(SOURCE), str(SOURCE / 'tests/worker_demo'), str(SOURCE / 'tests/console')]
        import browser_runtime_journey as support
        asyncio.run(_journey(result, stage))
        _check([row['case'] for row in result['cases']] == list(CASES))
        _check(result['browser_execution'] and result['http_execution'] and result['authorization_created'])
        result['passed'] = 3
    except BaseException as error:
        result['passed'] = len(result['cases'])
        result['failed'] = 1
        result['failure_case'] = stage[0]
        kind = type(error).__name__
        result['failure_type'] = kind if kind in ('AssertionError', 'TimeoutError', 'ValueError',
            'ImportError', 'ModuleNotFoundError', 'OSError', 'FileNotFoundError', 'Error',
            'PermissionError', 'RuntimeError') else 'HarnessError'
        if support is not None:
            result['failure_locations'] = support._failure_locations(error)
    print(json.dumps(result, sort_keys=True, separators=(',', ':')), flush=True)
    return 0 if result['passed'] == 3 and result['failed'] == 0 and result['cleanup_confirmed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
