"""Fixed native-browser readonly recovery observations; execution needs exact review.

Only the reviewed offline container may import this file. The original host
volume is never present. Fixture initialization happens once before observation;
neither readonly serving lifetime calls SyntheticConsoleApp._synchronize.
"""
import asyncio
import errno
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import threading
import traceback

ROOT = Path('/input')
SOURCE = ROOT / 'inputs/source'
BASE = Path('/tmp/readonly-original-fixture')
PORT = 18853
ORIGIN = 'http://127.0.0.1:18853'
CASES = ('readonly_page_and_live_refresh', 'dom_bypass_does_not_send_writes',
         'backend_rejects_valid_draft', 'clean_restart_preserves_original_bytes',
         'old_capability_rejected_after_restart')
CAPABILITIES = []
STAGE = 'entry'
WRITE = {'draft', 'register', 'authorize', 'execute-fixture'}


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def frozen(pin):
    raw = (ROOT / 'input-manifest.json').read_bytes()
    require(digest(raw) == pin, 'manifest_changed')
    rows = json.loads(raw)['sha256']
    require(all(digest((ROOT / path).read_bytes()) == value for path, value in rows.items()),
            'frozen_inputs_changed')


class Lifetime:
    """Internal lifetime guard, NOT proof of external domain admission."""
    def __init__(self, pin):
        self.pin = pin

    def __enter__(self):
        require(os.getpid() == 1 and os.getuid() == 65534 and sys.platform == 'linux',
                'fixed_reviewed_test_entry_required')
        frozen(self.pin)
        return self

    def __exit__(self, *error):
        frozen(self.pin)


def snapshot():
    rows = {}
    for path in sorted(BASE.rglob('*')):
        info = path.lstat()
        require(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode), 'unexpected_fixture_type')
        require(len(rows) < 512 and info.st_size <= 1024 * 1024, 'fixture_bound')
        rows[str(path.relative_to(BASE))] = ('directory' if path.is_dir() else digest(path.read_bytes()))
    return rows


@contextmanager
def serving(app, lifecycle):
    errors = []
    def serve():
        try:
            app.serve(max_requests=256, deadline_seconds=45)
        except BaseException as error:
            errors.append(type(error).__name__)
    thread = threading.Thread(target=serve, name='readonly-fixture-http', daemon=False)
    thread.start()
    lifecycle['started'] += 1
    try:
        yield
    finally:
        app.request_stop()
        thread.join(timeout=10)
        require(not thread.is_alive(), 'service_thread_unreaped')
        lifecycle['joined'] += 1
        require(not errors, 'service_thread_failed')


def take_capability(app):
    entry = app.take_url()
    prefix = ORIGIN + '/#v4-cap='
    require(entry.startswith(prefix), 'unexpected_origin')
    cap = entry[len(prefix):]
    require(re.fullmatch('[0-9a-f]{64}', cap) is not None, 'unexpected_capability_shape')
    CAPABILITIES.append(cap)
    return cap


async def direct(page, capability, action, payload):
    # Same-origin native fetch creates the real Origin header. No interception.
    return await page.evaluate('''async x => {
      const r=await fetch('/api/flow',{method:'POST',mode:'same-origin',
        credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'same-origin',
        headers:{'Content-Type':'application/json','Authorization':'Bearer '+x.capability},
        body:JSON.stringify({action:x.action,payload:x.payload})});
      const body=await r.json();return {status:r.status,ok:body.ok,error:body.error};
    }''', dict(capability=capability, action=action, payload=payload))


async def page_journey(page, cap, *, exercise_writes):
    global STAGE
    from playwright.async_api import expect
    STAGE = 'request-observer'
    actions = []
    def observed(request):
        if request.method == 'POST' and request.url == ORIGIN + '/api/flow':
            value = request.post_data_json
            require(len(actions) < 64, 'request_observation_bound')
            actions.append(value.get('action'))  # Never retain headers/URL/capability.
    page.on('request', observed)
    STAGE = 'goto'
    await page.goto(ORIGIN + '/#v4-cap=' + cap, wait_until='domcontentloaded')
    STAGE = 'project-visible'
    await expect(page.locator('#project-name')).to_have_text('local-synthetic-console')
    STAGE = 'binding-visible'
    await expect(page.locator('#flow-paths option')).to_have_count(1)
    STAGE = 'entry-marker'
    require(await page.evaluate("location.hash === '' && document.documentElement.dataset.v4ReadOnly === 'true'"),
            'readonly_entry_or_capability_not_cleared')
    STAGE = 'disabled-controls'
    require(await page.evaluate("['flow-inputs','flow-preview','flow-register','flow-authorize','flow-execute'].every(id=>document.getElementById(id).disabled)"),
            'writes_not_disabled')
    STAGE = 'readonly-notice'
    require('只读' in await page.locator('body').inner_text(), 'readonly_notice_absent')
    STAGE = 'refresh'
    async with page.expect_response(lambda r: r.url == ORIGIN + '/api/flow'
                                   and r.request.post_data_json.get('action') == 'resource-status') as response:
        await page.locator('#live-refresh').click()
    require((await response.value).status == 200, 'native_refresh_failed')
    if exercise_writes:
        STAGE = 'dom-bypass'
        await page.evaluate('''async () => {
          document.getElementById('flow-goal').value='Write a welcoming introduction';
          document.getElementById('flow-positive').value='Describe the project in one paragraph';
          document.getElementById('flow-negative').value='Do not change any executable or configuration';
          document.getElementById('flow-paths').options[0].selected=true;
          document.getElementById('flow-inputs').disabled=false;
          document.getElementById('flow-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}));
          for(const id of ['flow-register','flow-authorize','flow-execute']){
            const b=document.getElementById(id);b.disabled=false;b.click();
          }
          await new Promise(resolve=>setTimeout(resolve,100));
        }''')
        require(not WRITE.intersection(actions), 'dom_bypass_sent_write')
        payload = dict(goal='Write a welcoming introduction', allowed_paths=['docs/welcome.md'],
                       acceptance=dict(positive=['Describe the project in one paragraph'],
                                       negative=['Do not change any executable or configuration']))
        STAGE = 'backend-draft-refusal'
        reply = await direct(page, cap, 'draft', payload)
        require(reply == dict(status=409, ok=False, error='reconciliation_required'),
                'readonly_backend_did_not_reject_valid_draft')
        STAGE = 'read-after-refusal'
        read = await direct(page, cap, 'resource-status', {})
        require(read['status'] == 200 and read['ok'] is True, 'read_after_refusal_failed')
    page.remove_listener('request', observed)


def require_active_listener_exclusion():
    from framework.lite.console_server import _LoopbackServer, _Handler
    require(_LoopbackServer.allow_reuse_address is True
            and _LoopbackServer.allow_reuse_port is False, 'fixed_reuse_policy')
    other = _LoopbackServer(('127.0.0.1', PORT), _Handler, bind_and_activate=False)
    try:
        try:
            other.server_bind()
            other.server_activate()
        except OSError as error:
            require(error.errno == errno.EADDRINUSE, 'unexpected_duplicate_bind_error')
        else:
            raise AssertionError('active_listener_was_not_exclusive')
    finally:
        other.server_close()


async def journey(pin, result):
    from framework.lite.console_fixture_app import open_synthetic_app
    from framework.lite.console_fixture_launcher import open_fixture_console
    from playwright.async_api import async_playwright
    assets = SOURCE / 'apps/resource-console'
    # Fixture creation only: no serve_once/serve, no worker invocation or task grant.
    with open_synthetic_app(base=BASE, asset_root=assets, serving_boundary=Lifetime(pin),
                            fresh=True, port=PORT):
        pass
    original = snapshot()
    require((BASE / 'project/.ai-org/lock').is_file()
            and (BASE / 'original-inputs/lifecycle.lock').is_file(), 'original_locks_missing')
    args = dict(root=BASE / 'project', project_id='local-synthetic-console',
                actor='synthetic-console-owner', allowed_paths=['docs/welcome.md'],
                bootstrap_id='local-synthetic-console', artifact_root=BASE / 'original-inputs',
                asset_root=assets, port=PORT, fresh=False, fixture=None, invoke=None, read_only=True)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True, chromium_sandbox=False)
        try:
            context = await browser.new_context(service_workers='block', viewport=dict(width=1280,height=1000))
            context.set_default_timeout(12000)
            try:
                page = await context.new_page()
                with open_fixture_console(**args, serving_boundary=Lifetime(pin)) as app:
                    first = take_capability(app)
                    with serving(app, result['lifecycle']):
                        require_active_listener_exclusion()
                        result['active_listener_exclusive'] = True
                        await page_journey(page, first, exercise_writes=True)
                        require(snapshot() == original, 'readonly_requests_changed_original_bytes')
                require(snapshot() == original, 'first_cleanup_changed_original_bytes')
                result['passed'].extend(CASES[:3])
                # A replacement capability needs a new document; hash-only goto
                # on the old page would not rerun the one-shot bridge bootstrap.
                await page.close()
                page = await context.new_page()
                with open_fixture_console(**args, serving_boundary=Lifetime(pin)) as app:
                    second = take_capability(app)
                    require(second != first, 'restart_capability_reused')
                    with serving(app, result['lifecycle']):
                        await page_journey(page, second, exercise_writes=False)
                        require(await direct(page, first, 'resource-status', {}) ==
                                dict(status=403, ok=False, error='request_denied'), 'old_capability_accepted')
                        require(snapshot() == original, 'restart_changed_original_bytes')
                require(snapshot() == original, 'final_cleanup_changed_original_bytes')
                result['passed'].extend(CASES[3:])
                result['original_tree_sha256'] = digest(json.dumps(original,sort_keys=True).encode())
            finally:
                await context.close()
        finally:
            await browser.close()
            result['browser_closed'] = True


def main():
    require(len(sys.argv) == 2 and re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'exact_manifest_pin_required')
    pin = sys.argv[1]
    frozen(pin)
    sys.path.insert(0, str(SOURCE))
    result = dict(format='v4-readonly-browser-result/1', passed=[], expected=list(CASES),
                  lifecycle=dict(started=0,joined=0), browser_closed=False, provider_live=False,
                  engineering_accepted=False, original_host_volume_accessed=False,
                  input_hashes_unchanged=False, cleanup_confirmed=False, success=False)
    try:
        asyncio.run(journey(pin, result))
        require(result['passed'] == list(CASES), 'incomplete_cases')
        require(result['lifecycle'] == dict(started=2,joined=2) and result['browser_closed'], 'cleanup_incomplete')
        result['cleanup_confirmed'] = True
        frozen(pin)
        result['input_hashes_unchanged'] = True
        result['success'] = True
    except BaseException as error:
        result['error_type'] = type(error).__name__
        result['failure_stage'] = STAGE
        message = str(error)
        for cap in CAPABILITIES:
            message = message.replace(cap, '[CAPABILITY]')
        message = re.sub(r'[0-9a-f]{64}', '[PIN_OR_CAPABILITY]', message)
        result['bounded_error_message'] = message[:2048]
        result['error_message_truncated'] = len(message) > 2048
        result['trace_frames'] = [dict(file=Path(frame.filename).name,line=frame.lineno,function=frame.name)
                                  for frame in traceback.extract_tb(error.__traceback__)[-12:]]
    raw = json.dumps(result,sort_keys=True,separators=(',',':'))
    require(not any(cap in raw for cap in CAPABILITIES), 'secret_in_evidence')
    print(raw, flush=True)
    if not result['success']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
