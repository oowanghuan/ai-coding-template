"""Fixed five-case native-browser journey; prepared SOURCE, not host runnable.

The reviewed container preflight invokes this exact file as /input/browser-harness.py
with /usr/bin/python3 -I -B. Source is fixed at /input/source. These entry checks
are mistake guards, NOT isolation admission; the external reviewed container is
the boundary. No browser routes, header injection, fetch substitution, grant,
worker, provider or execution callback is supplied. Chromium's inner sandbox is
explicitly off in this bounded container experiment, never claimed as a boundary.

Reuse the real installed-authority intake fixture and existing browser helpers;
do not run their unittest suites. This checks normal close/reopen, not unknown
effect recovery. No HAR, trace, request headers or URLs are logged.
Stdout contains bounded synthetic evidence, a page-only PNG and one sanitized
v4-browser-journey/1 summary. Capabilities are never persisted in those records.
"""
import asyncio
import base64
from contextlib import contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sys
import threading
import time


SOURCE = Path('/input/source')
ORIGIN = 'http://127.0.0.1:18743'
FOREIGN = 'http://127.0.0.1:18744'
# Original server intentionally disables address reuse; avoid a TIME_WAIT rebind
# by moving only the restored listener, retaining the exact Store/bootstrap.
RESTART_ORIGIN = 'http://127.0.0.1:18745'
CASES = ('first_native_fetch_binding', 'browser_opaque_null_origin_rejected',
         'browser_foreign_origin_rejected', 'native_ui_draft_register',
         'clean_restart_original_provenance')


def _require(condition):
    if not condition:
        raise AssertionError('fixed journey assertion failed')


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _failure_locations(error):
    """Bounded code locations only: no exception strings, source or locals."""
    rows = []
    traceback = error.__traceback__
    while traceback is not None:
        name = Path(traceback.tb_frame.f_code.co_filename).name
        rows.append(dict(file=name if re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', name)
                         else 'unknown-source', line=traceback.tb_lineno))
        rows = rows[-32:]
        traceback = traceback.tb_next
    return rows


async def _observe_negative(page, helper, observed, result, expected_origin, key):
    """Correlate one native request with one actual original transport result."""
    start = len(observed.transport_rows)
    outcome = None
    try:
        outcome = await helper(page, target_origin=ORIGIN, foreign_origin=FOREIGN)
    finally:
        rows = observed.transport_rows[start:]
        result[key] = dict(native_request=outcome, original_transport=rows)
    _require(outcome['request_observed'] is True)
    # DevTools header metadata is diagnostic only: do not replace the actual
    # transport's incoming wire observation with a presumed browser value.
    _require(rows == [dict(method='POST', origin=expected_origin,
                          capability_sent=False, http_status=403)])
    _require(observed.actions == ['describe'])


def _emit(value, limit):
    text = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    _require(len(text.encode('utf-8')) <= limit)
    print(text, flush=True)


def _raw_record(raw):
    _require(len(raw) <= 128 * 1024)
    return dict(sha256=_digest(raw), bytes_base64=base64.b64encode(raw).decode('ascii'))


def _evidence(stage, initial_raw, state_raw, original, records):
    # These are original bytes from this synthetic fixture only. Binding.json
    # includes its disposable /tmp root; no host path or browser capability.
    _require(all(name in ('binding.json', 'head.json', 'lifecycle.lock') or
                 re.fullmatch(r'request-[0-9]{8}\.json', name) for name in records))
    _require(len(records) <= 10)
    state = json.loads(state_raw)
    request = original['inputs']['registration']
    _emit(dict(format='v4-browser-evidence/1', stage=stage,
        initial_state=_raw_record(initial_raw), state=_raw_record(state_raw),
        provenance=original, registration_request=request,
        registration_receipt=state['operations'][request['operation_id']],
        initial_revision=json.loads(initial_raw)['revision'], revision=state['revision'],
        request_chain={name: _raw_record(raw) for name, raw in records.items()
                       if name != 'lifecycle.lock'}), 512 * 1024)


def _failure_evidence(fixture, stage):
    """Preserve available original fixture bytes, without claiming validation."""
    state_path = getattr(fixture, 'state_path', None)
    root = getattr(fixture, 'root', None)
    records = {}
    if root is not None:
        directory = root.parent / 'trusted-original-inputs'
        if directory.is_dir():
            for path in directory.iterdir():
                if path.name in ('binding.json', 'head.json') or re.fullmatch(r'request-[0-9]{8}\.json', path.name):
                    _require(len(records) < 10)
                    records[path.name] = _raw_record(path.read_bytes())
    _emit(dict(format='v4-browser-evidence/1', stage='failure_unverified', failure_case=stage,
        state=_raw_record(state_path.read_bytes()) if state_path is not None and state_path.is_file() else None,
        request_chain=records, verified=False), 512 * 1024)


def _processes():
    """Only PID/parent/start identity metadata, never arguments or environment."""
    result = {}
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            raw = (entry / 'stat').read_text()
            fields = raw[raw.rindex(')') + 2:].split()
            result[int(entry.name)] = (int(fields[1]), fields[19])
        except (FileNotFoundError, ProcessLookupError):
            continue
    return result


def _owned_children():
    rows = _processes()
    owned = {os.getpid()}
    while True:
        added = {pid for pid, (parent, _) in rows.items() if parent in owned}
        if added <= owned:
            break
        owned.update(added)
    return {pid: rows[pid][1] for pid in owned if pid != os.getpid()}


class _BlankPage(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        body = b'<!doctype html><meta charset="utf-8"><title>Local negative fixture</title>'
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy',
                         "default-src 'none'; frame-src about:; connect-src http://127.0.0.1:18743")
        self.end_headers()
        self.wfile.write(body)


class _BlankServer(HTTPServer):
    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(2)
        return connection, address


@contextmanager
def _serving(server, lifecycle):
    """One owned bounded request thread. Stop/join precedes socket/Store close."""
    stopped = threading.Event()
    errors = []
    server.timeout = 0.1
    # BaseServer would otherwise print a raw exception/traceback. Preserve a
    # failure observation without logging request details; no response is faked.
    server.handle_error = lambda request, address: errors.append(True)

    def loop():
        try:
            while not stopped.is_set():
                server.handle_request()
        except BaseException:
            errors.append(True)  # Do not leak URL/header/path exception text.

    thread = threading.Thread(target=loop, name='fixed-console-fixture', daemon=True)
    thread.start()
    lifecycle['threads_started'] += 1
    try:
        yield
    finally:
        stopped.set()
        thread.join(timeout=6)
        if not thread.is_alive():
            lifecycle['threads_joined'] += 1
        _require(not thread.is_alive() and not errors)


class _ObservedController:
    """Observation only: delegate unchanged requests to the actual controller."""
    def __init__(self, controller, state_path):
        self.controller = controller
        self.state_path = state_path
        self.actions = []
        self.draft_unchanged = None
        self.transport_rows = []

    def handle(self, action, payload):
        self.actions.append(action)
        before = self.state_path.read_bytes()
        result = self.controller.handle(action, payload)
        if action == 'draft':
            self.draft_unchanged = before == self.state_path.read_bytes()
        return result


class _ObservedTransport:
    """Delegate both original transport APIs unchanged; never mock a result."""
    def __init__(self, actual, rows):
        self.actual = actual
        self.rows = rows

    def handle_request(self, method, target, headers, body):
        result = self.actual.handle_request(method, target, headers, body)
        if method == 'POST' and target == '/api/flow':
            pairs = [(name.lower(), value) for name, value in headers]
            origins = [value for name, value in pairs if name == 'origin']
            origin = origins[0] if len(origins) == 1 else None
            self.rows.append(dict(method='POST',
                origin=origin if origin in (None, 'null', ORIGIN, FOREIGN, RESTART_ORIGIN) else 'other',
                capability_sent=any(name == 'authorization' for name, _ in pairs),
                http_status=result['status']))
        return result

    def mark_delivery_unknown(self):
        return self.actual.mark_delivery_unknown()


async def _browser_phase(playwright, controller, state_path, resources, lifecycle,
                         seen_children, stage, exercise, result, origin=ORIGIN):
    from framework.lite.console_server import open_console_server

    capability = secrets.token_hex(32)
    observed = _ObservedController(controller, state_path)
    with open_console_server(controller=observed, origin=origin,
                             capability=capability, resources=resources) as server:
        server.transport = _ObservedTransport(server.transport, observed.transport_rows)
        with _serving(server, lifecycle):
            browser = await playwright.chromium.launch(
                headless=True, chromium_sandbox=False, timeout=20000)
            result['browser_execution'] = True
            lifecycle['browsers_started'] += 1
            seen_children.update(_owned_children())
            try:
                version = browser.version
                _require(isinstance(version, str) and len(version) <= 64)
                result['browser_version'] = version
                context = await browser.new_context(service_workers='block',
                                                    viewport=dict(width=1280, height=900))
                try:
                    def response_seen(response):
                        if response.url.startswith(origin + '/'):
                            result['http_execution'] = True
                    context.on('response', response_seen)
                    context.set_default_timeout(10000)
                    context.set_default_navigation_timeout(10000)
                    page = await context.new_page()
                    await exercise(page, context, observed, capability, stage)
                    seen_children.update(_owned_children())
                finally:
                    await context.close()
            finally:
                await browser.close()
                lifecycle['browsers_closed'] += 1
    return version


async def _journey(result, stage):
    # Only the admitted entry below adds repository paths. Importing this source
    # for inspection does not import product code or launch a browser.
    from playwright.async_api import async_playwright
    from importlib.metadata import version
    from test_lite_intake import LiteIntakeTests
    from browser_handshake_cases import (first_binding_with_browser_generated_origin,
        opaque_origin_is_rejected, foreign_origin_is_rejected)
    from browser_fixture_journey import draft_and_register_fixed_document
    from framework.lite.console_bootstrap import ConsoleBootstrap
    from framework.lite.console_server import console_resources
    from framework.local.storage import fingerprint
    from framework.local.store import Store

    fixture = LiteIntakeTests(methodName='runTest')
    lifecycle = result['lifecycle']
    result['playwright_version'] = version('playwright')
    seen_children = {}
    finished = False
    _require(not _owned_children())
    try:
        stage[0] = 'fixture_setup'
        Path('/tmp/home').mkdir(mode=0o700, exist_ok=True)
        fixture.setUp()
        store = Store(fixture.root)
        initial = store.inspect()['state']
        initial_raw = fixture.state_path.read_bytes()
        original_document = (fixture.root / 'docs/welcome.md').read_bytes()
        artifacts = fixture.root.parent / 'trusted-original-inputs'
        artifacts.mkdir(mode=0o700)
        resources = console_resources(SOURCE / 'apps/resource-console')
        args = dict(root=fixture.root, project_id=initial['snapshot']['project']['id'],
                    actor='fixture-owner', allowed_paths=['docs/welcome.md'],
                    bootstrap_id='fixture-browser-console', artifact_root=artifacts)

        def checked_registration(controller, observed, page_result):
            original = controller.original_provenance()
            inputs = original['inputs']
            request = inputs['registration']
            state = store.inspect()['state']
            operation = request['operation_id']
            receipt = state['operations'][operation]
            draft = request['payload']
            _require(observed.actions == ['describe', 'draft', 'register'])
            _require(observed.draft_unchanged is True)
            _require(page_result['handle'] == inputs['handle'])
            _require(page_result['registration_operation_id'] == operation)
            _require(set(state['operations']) - set(initial['operations']) == {operation})
            _require(state['revision'] == initial['revision'] + 1 == receipt['revision'])
            _require(request['expected_revision'] == initial['revision'])
            _require(receipt['status'] == 'committed' and receipt['action'] == 'register-document-task')
            _require(receipt['actor'] == 'fixture-owner')
            _require(receipt['intent'] == fingerprint(dict(action='register-document-task',
                     payload=draft, actor='fixture-owner')))
            _require(receipt['result'] == dict(wp_id=draft['work_package']['id'], state='planned',
                draft_sha256=fingerprint(draft), baseline_sha=draft['context']['baseline_sha'],
                source_context_sha256=fingerprint(draft['context']),
                execution_authorized=False, worker_started=False))
            _require(inputs['attempted'] == ['registration'] and inputs['authorization'] is None)
            _require(state['snapshot']['authorizations'] == initial['snapshot']['authorizations'] == [])
            _require(state['snapshot']['assignments'] == [] and state['deliveries'] == {})
            wp = next(w for w in state['snapshot']['work_packages'] if w['id'] == draft['work_package']['id'])
            _require(wp == draft['work_package'] and wp['state'] == 'planned')
            _require(wp['authorization_ref'] is None and wp['assignment_ref'] is None)
            _require((fixture.root / 'docs/welcome.md').read_bytes() == original_document)
            _require(not store.inspect()['consistency_errors'])
            return original, state

        async with async_playwright() as playwright:
            with ConsoleBootstrap(**args, fresh=True) as controller:
                lifecycle['bootstraps_opened'] += 1

                async def first(page, context, observed, capability, current):
                    current[0] = CASES[0]
                    await first_binding_with_browser_generated_origin(page, origin=ORIGIN, capability=capability)
                    _require(observed.actions == ['describe'])
                    _require(fixture.state_path.read_bytes() == initial_raw)
                    result['cases'].append(dict(case=current[0], passed=True))
                    with _BlankServer(('127.0.0.1', 18744), _BlankPage) as foreign:
                        with _serving(foreign, lifecycle):
                            other = await context.new_page()
                            try:
                                current[0] = CASES[1]
                                await _observe_negative(other, opaque_origin_is_rejected,
                                    observed, result, 'null', 'null_origin_observation')
                                _require(observed.actions == ['describe'])
                                _require(fixture.state_path.read_bytes() == initial_raw)
                                result['cases'].append(dict(case=current[0], passed=True,
                                                           capability_sent=False))
                                current[0] = CASES[2]
                                await _observe_negative(other, foreign_origin_is_rejected,
                                    observed, result, FOREIGN, 'foreign_origin_observation')
                            finally:
                                await other.close()
                    _require(observed.actions == ['describe'])
                    _require(fixture.state_path.read_bytes() == initial_raw)
                    result['cases'].append(dict(case=current[0], passed=True))
                    current[0] = CASES[3]
                    registered = await draft_and_register_fixed_document(page, origin=ORIGIN)
                    checked_registration(controller, observed, registered)
                    _require(await page.locator('#flow-authorize').is_disabled())
                    _require(await page.locator('#flow-execute').is_disabled())
                    _require(await page.evaluate('location.hash') == '')
                    png = await page.screenshot(type='png', full_page=False, timeout=10000)
                    _require(len(png) <= 1024 * 1024)
                    _emit(dict(format='v4-browser-screenshot/1', sha256=_digest(png),
                               png_base64=base64.b64encode(png).decode('ascii')), 1400 * 1024)
                    result['cases'].append(dict(case=current[0], passed=True))

                result['browser_version'] = await _browser_phase(playwright, controller,
                    fixture.state_path, resources, lifecycle, seen_children, stage, first, result)
                original = controller.original_provenance()
                state_raw = fixture.state_path.read_bytes()
                record_bytes = {p.name: p.read_bytes() for p in artifacts.iterdir()}
                handle = original['inputs']['handle']
                _evidence('registered', initial_raw, state_raw, original, record_bytes)
            lifecycle['bootstraps_closed'] += 1

            stage[0] = CASES[4]
            _require(lifecycle['browsers_closed'] == 1)
            _require(lifecycle['threads_started'] == lifecycle['threads_joined'])
            with ConsoleBootstrap(**args, fresh=False) as restored:
                lifecycle['bootstraps_opened'] += 1
                _require(restored.original_provenance() == original)

                async def reopened(page, context, observed, capability, current):
                    async with page.expect_response(lambda response:
                            response.url == RESTART_ORIGIN + '/api/flow' and
                            response.request.method == 'POST') as pending:
                        await first_binding_with_browser_generated_origin(page, origin=RESTART_ORIGIN, capability=capability)
                    _require(observed.actions == ['describe'])
                    response = await pending.value
                    response_body = await response.json()
                    _require(response_body['ok'] is True)
                    displayed = response_body['result']['flow']
                    _require(displayed['handle'] == handle)
                    _require(displayed['registration']['status'] == 'committed')
                    _require(displayed['registration']['operation_id'] == original['inputs']['registration']['operation_id'])
                    _require(displayed['authorization']['receipt_status'] == 'absent')
                    _require(displayed['worker_execution_supported'] is False)
                    _require(displayed['reconciliation_required'] is False)
                    labels = await page.locator('#flow-result dt').all_text_contents()
                    values = await page.locator('#flow-result dd').all_text_contents()
                    _require(len(labels) == len(values) and len(set(labels)) == len(labels))
                    shown = dict(zip(labels, values))
                    _require(shown['任务'] == displayed['wp_id'])
                    _require(shown['登记原操作'] == displayed['registration']['operation_id'])
                    _require(shown['登记回执'] == '已记录提交')
                    _require(shown['批准回执'] == '未观察到提交')
                    _require(await page.locator('#flow-register').is_disabled())
                    _require(await page.locator('#flow-authorize').is_disabled())
                    _require(await page.locator('#flow-execute').is_disabled())

                await _browser_phase(playwright, restored, fixture.state_path, resources,
                    lifecycle, seen_children, stage, reopened, result, origin=RESTART_ORIGIN)
                _require(restored.original_provenance() == original)
                _require(fixture.state_path.read_bytes() == state_raw)
                _require({p.name: p.read_bytes() for p in artifacts.iterdir()} == record_bytes)
                _evidence('restored', initial_raw, fixture.state_path.read_bytes(),
                          restored.original_provenance(),
                          {p.name: p.read_bytes() for p in artifacts.iterdir()})
            lifecycle['bootstraps_closed'] += 1
            result['cases'].append(dict(case=CASES[4], passed=True))
            result['original_state_sha256'] = _digest(state_raw)
            result['original_request_chain_sha256'] = fingerprint(original)
            result['restart_listener_changed'] = True

        stage[0] = 'cleanup'
        deadline = time.monotonic() + 5
        while True:
            # Only after Playwright/its transport have exited: this fixed
            # container's PID 1 may adopt already-exited Chromium descendants.
            # Reaping zombies is not signalling or claiming a live child stopped.
            if os.getpid() == 1:
                for _ in range(256):
                    try:
                        reaped, _status = os.waitpid(-1, os.WNOHANG)
                    except ChildProcessError:
                        break
                    if reaped == 0:
                        break
                    lifecycle['reaped_exited_children'] += 1
            processes = _processes()
            survivors = [pid for pid, start in seen_children.items()
                         if pid in processes and processes[pid][1] == start]
            if not survivors and not _owned_children():
                break
            _require(time.monotonic() < deadline)
            await asyncio.sleep(0.1)
        lifecycle['observed_child_count'] = len(seen_children)
        lifecycle['observed_children_gone'] = True
        _require(lifecycle['browsers_started'] == lifecycle['browsers_closed'] == 2)
        _require(lifecycle['bootstraps_opened'] == lifecycle['bootstraps_closed'] == 2)
        _require(lifecycle['threads_started'] == lifecycle['threads_joined'] == 3)
        finished = True
    finally:
        # Fixture cleanup occurs only after the nested browser/service/controller
        # contexts unwind. The outer runtime also has its independent deadline.
        if not finished:
            try:
                _failure_evidence(fixture, stage[0])
            except BaseException:
                result['failure_evidence_unavailable'] = True
        _require(fixture.doCleanups())
    result['cleanup_confirmed'] = True


def main():
    result = dict(format='v4-browser-journey/1', cases=[], passed=0, failed=0,
        source_scope='handshake_register_clean_restart', chromium_inner_sandbox_enabled=False,
        browser_execution=False, http_execution=False, cleanup_confirmed=False,
        authorization_created=False, worker_execution=False, provider_live=False,
        engineering_accepted=False, recovery_scope='normal_clean_restart_only',
        lifecycle=dict(threads_started=0, threads_joined=0, browsers_started=0,
            browsers_closed=0, bootstraps_opened=0, bootstraps_closed=0,
            observed_children_gone=False, observed_child_count=0, reaped_exited_children=0))
    stage = ['entry']
    try:
        _require(sys.platform == 'linux' and sys.flags.isolated and sys.flags.dont_write_bytecode)
        # runpy replaces argv[0] while retaining the preflight's manifest pin.
        _require(len(sys.argv) == 2 and sys.argv[0] == '/input/browser-harness.py'
                 and re.fullmatch('[0-9a-f]{64}', sys.argv[1]) is not None)
        _require(SOURCE.is_dir())
        sys.path[:0] = [str(SOURCE), str(SOURCE / 'tests/worker_demo'), str(SOURCE / 'tests/console')]
        asyncio.run(_journey(result, stage))
        _require([row['case'] for row in result['cases']] == list(CASES))
        _require(result['browser_execution'] and result['http_execution'])
        result.update(passed=5)
    except BaseException as error:
        result['passed'] = len(result['cases'])
        result['failed'] = 1
        result['failure_case'] = stage[0]
        kind = type(error).__name__
        result['failure_type'] = kind if kind in ('AssertionError', 'TimeoutError',
            'FileNotFoundError', 'ImportError', 'ModuleNotFoundError', 'OSError',
            'PermissionError', 'ValueError', 'RuntimeError', 'Error') else 'HarnessError'
        result['failure_locations'] = _failure_locations(error)
    print(json.dumps(result, sort_keys=True, separators=(',', ':')), flush=True)
    return 0 if result['passed'] == 5 and result['failed'] == 0 and result['cleanup_confirmed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
