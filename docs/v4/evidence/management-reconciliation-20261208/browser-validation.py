"""Fixed offline management page validation; never serves or imports a Store.

This harness itself needs independent review. Only the exact externally reviewed
container may execute it; file-page fixtures are owned temporary test data.
"""
import asyncio
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback

ROOT = Path('/input')
ASSETS = ROOT / 'apps/resource-console'
FIXTURES = Path('/tmp/management-reconciliation-fixtures')
NODE = Path('/usr/local/lib/python3.12/dist-packages/playwright/driver/node')
NODE_SHA = 'c8c5721679d8d1a09e9987e345d5f9a64899bb85f7a384783ba8a93e6e62348a'
PAGE_FILES = ('management.html', 'management.js', 'management.css',
              'management-model.js', 'management-snapshot.js', 'management-proposal.js',
              'management-current-snapshot.js', 'management-reconcile.js', 'styles.css')
CASES = ('original_proposal_preview_and_exact_download', 'advanced_source_comparison_preview',
         'current_authority_conflict', 'missing_current_refusal', 'stale_current_refusal',
         'literal_advice_comparison_text', 'input_and_clear_invalidate_comparison')
STAGE = 'entry'


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def frozen(pin):
    raw = (ROOT / 'input-manifest.json').read_bytes()
    require(sha(raw) == pin, 'input_manifest_pin')
    mapping = json.loads(raw)['sha256']
    require(all(sha((ROOT / name).read_bytes()) == digest for name, digest in mapping.items()),
            'input_bytes_changed')


def snapshot(current=False):
    raw = (ASSETS / ('management-current-snapshot.js' if current else 'management-snapshot.js')).read_text()
    prefix = 'globalThis.' + ('V4_MANAGEMENT_CURRENT_SNAPSHOT' if current else 'V4_MANAGEMENT_SNAPSHOT') + ' = '
    require(raw.count(prefix) == 1, 'fixed_snapshot_assignment')
    value, end = json.JSONDecoder().raw_decode(raw.split(prefix, 1)[1])
    require(raw.split(prefix, 1)[1][end:].strip() == ';', 'snapshot_tail')
    return value


def fragment(value):
    text = value['ledgerText']
    require(text.count('<!-- v4-continuation-ready:v1 -->') == 1, 'one_ready_fragment')
    return json.JSONDecoder().raw_decode(text.split('```json', 1)[1].lstrip())[0]


def negative_fixture(name, original, modify):
    require(name in ('authority-conflict', 'current-missing', 'current-stale'), 'fixed_negative_name')
    destination = FIXTURES / name
    destination.mkdir(exist_ok=False)
    for filename in PAGE_FILES:
        (destination / filename).write_bytes((ASSETS / filename).read_bytes())
    value = copy.deepcopy(original)
    data = fragment(value)
    modify(value, data)
    if name == 'current-missing':
        encoded = 'null'
    else:
        value['ledgerText'] = '<!-- v4-continuation-ready:v1 -->\n```json\n' + json.dumps(data, ensure_ascii=False) + '\n```\n<!-- /v4-continuation-ready -->'
        value['metadata']['ledgerSha256'] = sha(value['ledgerText'].encode())
        encoded = json.dumps(value, ensure_ascii=False).replace('<', '\\u003c')
    # Explicitly synthetic negative current snapshot only, never current authority.
    (destination / 'management-current-snapshot.js').write_text('globalThis.V4_MANAGEMENT_CURRENT_SNAPSHOT = ' + encoded + ';\n')
    return destination / 'management.html'


def run_node(result):
    require(NODE.is_file() and not NODE.is_symlink() and sha(NODE.read_bytes()) == NODE_SHA,
            'actual_cached_node_pin')
    completed = subprocess.run([str(NODE), '--jitless', '/input/tests/console/test_management_reconcile.js'],
        stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
        env=dict(PATH='/usr/bin:/bin', HOME='/tmp/home', LANG='C.UTF-8'))
    stdout, stderr = completed.stdout, completed.stderr
    result['node'] = dict(exit_code=completed.returncode, stdout=stdout[:131072].decode('utf-8', 'replace'),
        stderr=stderr[:16384].decode('utf-8', 'replace'), node_sha256=NODE_SHA,
        output_truncated=len(stdout) > 131072 or len(stderr) > 16384)
    require(not result['node']['output_truncated'], 'node_output_bound')
    rows = [json.loads(line) for line in stdout.decode().splitlines() if line.startswith('{')]
    require(len(rows) == 1 and completed.returncode == 0, 'node_single_success_receipt')
    receipt = rows[0]
    contract = json.loads((ROOT / 'suite-contract.json').read_bytes())
    case_rows = receipt.get('cases', [])
    names = [row.get('name') for row in case_rows]
    require(receipt.get('format') == 'v4-management-reconcile-tests/1'
            and names == contract['node_cases'] and len(names) == len(set(names))
            and all(row.get('passed') is True for row in case_rows)
            and receipt.get('effects') == dict(fetch=0, storage=0)
            and receipt.get('count') == receipt.get('passed') == len(contract['node_cases'])
            and receipt.get('failed') == 0, 'exact_node_case_results')
    require(receipt.get('sourceHashes') == {key: sha((ASSETS / name).read_bytes())
            for key, name in [('model', 'management-model.js'), ('proposal', 'management-proposal.js'), ('snapshot', 'management-snapshot.js'), ('reconcile', 'management-reconcile.js')]},
            'node_source_hashes')
    result['node'].update(receipt)
    result['node']['cases'] = names


async def journey(result):
    global STAGE
    from playwright.async_api import async_playwright, expect
    original, current = snapshot(), snapshot(True)
    original_data, current_data = fragment(original), fragment(current)
    identity = 'wp303-console-attention'
    require(original['metadata']['revision'] == 'c301581c9e6b91974a39ac11ef4f1ab5e020bbd8', 'original_revision')
    require(current['metadata']['revision'] == 'a195d31c38643442f8e2b401e41068d8be291f49', 'current_revision')
    require(len(original_data['items']) == len(current_data['items']) == 32, 'original_task_set')
    goal = '将原任务关联到计划、责任和交付检查；对照较新记录后再由 Lead 登记。'
    responsibility = '建议 Project Lead 核对来源，Reviewer 独立检查；这不是实际派单。'
    addition = '来源变化必须展示差异，再由 Lead 核对登记；建议不得自动变成已验收。'
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True, chromium_sandbox=False, timeout=20000)
        try:
            result['browser_version'] = browser.version
            context = await browser.new_context(service_workers='block', accept_downloads=True,
                                                viewport=dict(width=1280, height=1000))
            context.set_default_timeout(8000)
            try:
                page = await context.new_page()
                window = {'download': False}
                def request_seen(request):
                    allowed = request.url.startswith(ASSETS.as_uri() + '/') or request.url.startswith(FIXTURES.as_uri() + '/')
                    allowed = allowed or (window['download'] and request.method == 'GET' and request.url.startswith('blob:null/'))
                    if not allowed:
                        result['unexpected_requests'].append(dict(method=request.method, scheme=request.url.split(':', 1)[0]))
                context.on('request', request_seen)
                page.on('download', lambda _: result.__setitem__('download_count', result['download_count'] + 1))
                page.on('pageerror', lambda error: result['page_errors'].append(str(error)[:1024]))
                async def prepare(url, advice=goal):
                    await page.goto(url, wait_until='load')
                    await expect(page.locator('#management-content')).to_be_visible()
                    await expect(page.locator('#proposal-reconcile')).to_be_disabled()
                    await expect(page.locator('#proposal-comparison')).to_be_hidden()
                    await page.locator('#proposal-task').select_option(identity)
                    await page.locator('#proposal-goal').fill(advice)
                    await page.locator('#proposal-responsibility').fill(responsibility)
                    await page.locator('#proposal-acceptance').fill(addition)
                    await page.locator('#management-proposal-form button[type="submit"]').click()
                    await expect(page.locator('#proposal-preview')).to_be_visible()
                    await expect(page.locator('#proposal-reconcile')).to_be_enabled()
                    return json.loads(await page.locator('#proposal-result').text_content())
                async def compare(outcome):
                    await page.locator('#proposal-reconcile').click()
                    await expect(page.locator('#proposal-comparison')).to_be_visible()
                    await expect(page.locator('#proposal-comparison-status')).to_have_attribute('data-outcome', outcome)
                STAGE = 'original-proposal-download'
                draft = await prepare((ASSETS / 'management.html').as_uri())
                before = await page.evaluate('JSON.stringify([globalThis.V4_MANAGEMENT_SNAPSHOT,globalThis.V4_MANAGEMENT_CURRENT_SNAPSHOT])')
                require(draft['subject']['taskId'] == identity and draft['subject']['sourceRevision'] == original['metadata']['revision'], 'original_task_source_changed')
                require(draft['submissionStatus'] == 'not_submitted' and all(draft[k] is False for k in ('registered','assigned','accepted','executionAuthorized','authorityWritten','providerLive')), 'proposal_authority')
                raw = (await page.locator('#proposal-result').text_content()) + '\n'
                window['download'] = True
                try:
                    async with page.expect_download() as event:
                        await page.locator('#proposal-download').click()
                    download = await event.value
                    require(download.suggested_filename == 'v4-management-proposal.json', 'filename')
                    destination = FIXTURES / 'proposal.json'
                    await download.save_as(destination)
                    data = destination.read_bytes()
                    require(data == raw.encode() and len(data) <= 65536, 'download_changed_preview')
                finally:
                    window['download'] = False
                result['downloaded_proposal'] = dict(byte_count=len(data),sha256=sha(data),content_utf8=data.decode(),original_task_and_source_verified=True,no_authority_written=True)
                result['passed'].append(CASES[0])
                STAGE = 'advanced-source-comparison'
                await compare('source_advanced')
                source = await page.locator('#proposal-comparison-source').inner_text()
                require(all(x['metadata'][k] in source for x in (original,current) for k in ('revision','observedAt','ledgerSha256')), 'both_provenance_records')
                require('未实时查询 GitHub' in source and '不能自动套用' in await page.locator('#proposal-comparison-status').inner_text(), 'comparison_not_authority')
                await expect(page.locator('#proposal-registration-preview')).to_be_visible()
                registration = await page.locator('#proposal-registration-text').text_content()
                require(identity in registration and original['metadata']['revision'] in registration and current['metadata']['revision'] in registration, 'registration_original_identity')
                require(goal in registration and responsibility in registration, 'proposed_text_missing')
                changes = await page.locator('#proposal-comparison-diffs').text_content()
                require('下一步' in changes and '进展与证据' in changes and '任务更新时间' in changes, 'actual_source_diffs_missing')
                await expect(page.locator('#proposal-suggested-changes')).to_be_visible()
                advice=await page.locator('#proposal-suggested-changes').inner_text()
                current_task=next(t for t in current_data['items'] if t['id']==identity)
                require(all(x in advice for x in [goal,responsibility,addition,current_task['owner_role']]+current_task['acceptance']), 'current_and_proposed_changes_missing')
                require('不代表人员已认领' in advice and '未登记明确' in advice, 'proposed_changes_claim_assignment_or_goal')
                require(await page.evaluate('JSON.stringify([globalThis.V4_MANAGEMENT_SNAPSHOT,globalThis.V4_MANAGEMENT_CURRENT_SNAPSHOT])') == before, 'comparison_mutated_source')
                await page.set_viewport_size(dict(width=320,height=800))
                require(await page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'comparison_narrow_overflow')
                await page.set_viewport_size(dict(width=1280,height=1000))
                await page.locator('#proposal-changes-title').scroll_into_view_if_needed()
                screenshot = await page.screenshot(type='jpeg', quality=65, full_page=False)
                require(len(screenshot) <= 150000, 'screenshot_bound')
                result['screenshot'] = dict(stage='current_and_proposed_changes_preview',mime='image/jpeg',page_only=True,viewport=dict(width=1280,height=1000),byte_count=len(screenshot),sha256=sha(screenshot),data_base64=base64.b64encode(screenshot).decode())
                result['comparison_registration_preview'] = dict(sha256=sha(registration.encode()),content_utf8=registration,submitted=False)
                result['passed'].append(CASES[1])
                STAGE = 'authority-conflict'
                def authority(value, rows):
                    task=next(x for x in rows['items'] if x['id']==identity)
                    task['authorization_ref']='OD-10'
                negative = negative_fixture('authority-conflict', current, authority)
                await prepare(negative.as_uri())
                await compare('conflict')
                require('原授权' in await page.locator('#proposal-comparison-diffs').text_content(), 'authority_diff_missing')
                await expect(page.locator('#proposal-registration-preview')).to_be_visible()
                conflict_text=await page.locator('#proposal-registration-text').text_content()
                require('conflict' in conflict_text and '不得直接应用' in conflict_text and 'OD-10' in conflict_text, 'conflict_preview_not_explicit')
                require(await page.locator('#proposal-registration-preview').get_attribute('open') is None, 'conflict_raw_autoexpanded')
                result['passed'].append(CASES[2])
                STAGE = 'missing-current'
                negative = negative_fixture('current-missing', current, lambda value, rows: None)
                await prepare(negative.as_uri())
                await compare('unverifiable')
                await expect(page.locator('#proposal-registration-preview')).to_be_hidden()
                result['passed'].append(CASES[3])
                STAGE = 'stale-current'
                def stale(value, rows): value['metadata']['observedAt']='2000-01-01T00:00:00Z'
                negative = negative_fixture('current-stale', current, stale)
                await prepare(negative.as_uri())
                await compare('unverifiable')
                await expect(page.locator('#proposal-registration-preview')).to_be_hidden()
                result['passed'].append(CASES[4])
                STAGE = 'literal-advice'
                hostile='<img src="https://invalid.example/reconcile" onerror="globalThis.__RECONCILE_XSS=1"><script>globalThis.__RECONCILE_XSS=1</script>'
                await prepare((ASSETS / 'management.html').as_uri(),hostile)
                await compare('source_advanced')
                escaped=await page.locator('#proposal-registration-text').text_content()
                require('\\u003cimg' in escaped and '<img' not in escaped and '__RECONCILE_XSS' in escaped, 'advice_not_escaped_data')
                require(await page.locator('#proposal-comparison img, #proposal-comparison script, #proposal-preview img').count()==0 and await page.evaluate('typeof globalThis.__RECONCILE_XSS === "undefined"'), 'advice_html_executed')
                result['passed'].append(CASES[5])
                STAGE = 'invalidation-clear'
                await page.locator('#proposal-goal').fill(goal+' 修改后的建议。')
                for selector in ('#proposal-download','#proposal-reconcile'): await expect(page.locator(selector)).to_be_disabled()
                await expect(page.locator('#proposal-comparison')).to_be_hidden()
                require(not await page.locator('#proposal-registration-text').text_content(), 'stale_registration_not_cleared')
                await expect(page.locator('#proposal-suggested-changes')).to_be_hidden()
                require(not await page.locator('#proposal-suggested-changes').text_content(), 'stale_suggestions_not_cleared')
                await page.evaluate("for(const id of ['proposal-download','proposal-reconcile']){const b=document.getElementById(id);b.disabled=false;b.click()}")
                await page.wait_for_timeout(100)
                await expect(page.locator('#proposal-comparison')).to_be_hidden()
                require(result['download_count']==1, 'invalidated_download')
                await page.locator('#management-proposal-form button[type="submit"]').click()
                await compare('source_advanced')
                await page.locator('#proposal-clear').click()
                await expect(page.locator('#proposal-comparison')).to_be_hidden()
                await expect(page.locator('#proposal-reconcile')).to_be_disabled()
                require(not await page.locator('#proposal-registration-text').text_content(), 'clear_registration_retained')
                for identifier in ('proposal-goal','proposal-responsibility','proposal-acceptance','proposal-task'):
                    await expect(page.locator('#'+identifier)).to_have_value('')
                require(await page.evaluate('JSON.stringify([globalThis.V4_MANAGEMENT_SNAPSHOT,globalThis.V4_MANAGEMENT_CURRENT_SNAPSHOT])') == before, 'final_source_mutation')
                result['passed'].append(CASES[6])
            finally:
                await context.close()
        finally:
            await browser.close()
            result['browser_closed'] = True


def main():
    global STAGE
    require(len(sys.argv) == 2 and re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'fixed_pin_required')
    pin = sys.argv[1]
    require(os.getpid() == 1 and os.getuid() == 65534 and sys.platform == 'linux', 'admitted_container_entry')
    frozen(pin)
    FIXTURES.mkdir(exist_ok=False)
    result = dict(format='v4-management-reconciliation-validation-result/1', expected=list(CASES), passed=[],
        browser_closed=False, success=False, cleanup_confirmed=False, input_hashes_unchanged=False,
        remaining_children_gone=False, provider_live=False, engineering_accepted=False,
        original_host_volume_accessed=False, host_service_started=False,
        chromium_inner_sandbox_enabled=False, unexpected_requests=[], page_errors=[], download_count=0)
    try:
        STAGE = 'node-contracts'
        run_node(result)
        asyncio.run(journey(result))
        require(result['passed'] == list(CASES), 'incomplete_browser_cases')
    except BaseException as error:
        result.update(error_type=type(error).__name__, failure_stage=STAGE,
                      bounded_error_message=str(error)[:4096],
                      trace_frames=[dict(file=Path(f.filename).name, line=f.lineno, function=f.name)
                                    for f in traceback.extract_tb(error.__traceback__)[-16:]])
    finally:
        shutil.rmtree(FIXTURES)
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            try:
                while os.waitpid(-1, os.WNOHANG)[0]:
                    pass
            except ChildProcessError:
                pass
            children = sorted(x.name for x in Path('/proc').iterdir() if x.name.isdecimal() and x.name != '1')
            if not children:
                break
            time.sleep(.05)
        result['remaining_children_gone'] = not children
        result['cleanup_confirmed'] = not FIXTURES.exists() and result['browser_closed'] and not children
        frozen(pin)
        result['input_hashes_unchanged'] = True
        result['success'] = (result['passed'] == list(CASES) and result['cleanup_confirmed']
                             and not result['unexpected_requests'] and not result['page_errors']
                             and 'error_type' not in result)
    raw = json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    require(len(raw.encode()) <= 524288, 'bounded_result')
    print(raw, flush=True)
    if not result['success']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
