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
from urllib.parse import quote

ROOT = Path('/input')
ASSETS = ROOT / 'apps/resource-console'
FIXTURES = Path('/tmp/management-receipt-fixtures')
NODE = Path('/usr/local/lib/python3.12/dist-packages/playwright/driver/node')
NODE_SHA = 'c8c5721679d8d1a09e9987e345d5f9a64899bb85f7a384783ba8a93e6e62348a'
PAGE_FILES = ('management.html', 'management.js', 'management.css', 'management-model.js', 'management-snapshot.js', 'management-proposal.js', 'management-current-snapshot.js', 'management-reconcile.js', 'management-receipt.js', 'management-receipt-data.js', 'styles.css')
CASES = ('historical_receipt_exact_original_refs', 'responsibility_and_delivery_handoffs_are_pending', 'other_task_cannot_borrow_record', 'changed_missing_partial_receipt_refused', 'changed_and_stale_source_invalidates_handoff', 'missing_crypto_has_no_success', 'asynchronous_close_reselection_and_source_change', 'receipt_mobile_320_layout', 'refreshed_source_proposal_comparison_regression')
STAGE = 'entry'


def stage(name):
    global STAGE
    require(name in ('node-contracts',) + CASES, 'fixed_progress_stage')
    STAGE = name
    print(json.dumps(dict(format='v4-management-receipt-validation-progress/1',stage=name)),flush=True)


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


def run_node(result):
    require(NODE.is_file() and not NODE.is_symlink() and sha(NODE.read_bytes()) == NODE_SHA,
            'actual_cached_node_pin')
    completed = subprocess.run([str(NODE), '--jitless', '/input/tests/console/test_management_receipt.js'],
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
    require(receipt.get('format') == 'v4-management-receipt-tests/1'
            and names == contract['node_cases'] and len(names) == len(set(names))
            and all(row.get('passed') is True for row in case_rows)
            and receipt.get('effects') == dict(fetch=0, storage=0, worker=0)
            and receipt.get('count') == receipt.get('passed') == len(contract['node_cases'])
            and receipt.get('failed') == 0, 'exact_node_case_results')
    require(receipt.get('sourceHashes') == {key: sha((ASSETS / name).read_bytes())
            for key, name in [('model', 'management-model.js'), ('receipt', 'management-receipt.js'), ('receipt-data', 'management-receipt-data.js'), ('snapshot', 'management-snapshot.js')]},
            'node_source_hashes')
    result['node'].update(receipt)
    result['node']['cases'] = names


async def journey(result):
    global STAGE
    from playwright.async_api import async_playwright, expect
    original, current = snapshot(), snapshot(True)
    identity = 'wp303-console-attention'
    require(original == current and original['metadata']['revision'] == 'd9671fa120d2f684cd6bff3a8d6d548f4dd58568', 'exact_refreshed_snapshot')
    text = (ASSETS / 'management-receipt-data.js').read_text().split('globalThis.V4_MANAGEMENT_RECEIPT_RAW = ', 1)[1]
    raw, tail = json.JSONDecoder().raw_decode(text)
    require(text[tail:].strip() == ';', 'fixed_receipt_assignment')
    bundle = json.loads(raw)
    proposal, binding, observed = (json.loads(bundle[key]) for key in ('proposalRaw', 'bindingRaw', 'observationRaw'))
    task = next(t for t in fragment(original)['items'] if t['id'] == identity)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True, chromium_sandbox=False, timeout=20000)
        try:
            result['browser_version'] = browser.version
            context = await browser.new_context(service_workers='block', accept_downloads=False, viewport=dict(width=1280, height=1000))
            context.set_default_timeout(8000)
            try:
                page = await context.new_page()
                def request_seen(request):
                    if not request.url.startswith(ASSETS.as_uri() + '/'):
                        result['unexpected_requests'].append(dict(method=request.method, scheme=request.url.split(':', 1)[0]))
                context.on('request', request_seen)
                page.on('download', lambda _: result.__setitem__('download_count', result['download_count'] + 1))
                page.on('pageerror', lambda error: result['page_errors'].append(str(error)[:1024]))
                async def evaluate(expression, argument=None):
                    return await asyncio.wait_for(page.evaluate(expression, argument), timeout=10)
                async def load():
                    await page.goto((ASSETS / 'management.html').as_uri(), wait_until='load')
                    await expect(page.locator('#management-content')).to_be_visible()
                async def select(task_id=identity):
                    await page.locator('#management-filter').select_option('all')
                    await page.locator('#management-search').fill(task_id)
                    await page.locator('article[data-task-id="'+task_id+'"] button').click()
                    await expect(page.locator('#management-detail')).to_be_visible()
                async def status(value):
                    await expect(page.locator('#receipt-status')).to_have_attribute('data-status', value)
                async def refused(value):
                    await status(value)
                    await expect(page.locator('#receipt-content')).to_be_hidden()
                    for name in ('receipt-responsibility','receipt-delivery'):
                        await expect(page.locator('#'+name)).to_be_disabled()
                async def gate():
                    # Explicit test instrumentation pauses only first original digest.
                    # Original cryptographic operation and receipt API still run unchanged.
                    await evaluate("""() => {
                      const digest=crypto.subtle.digest.bind(crypto.subtle);let first=true;
                      Object.defineProperty(crypto.subtle,'digest',{configurable:true,value:function(...args){
                        if(first){first=false;return new Promise(resolve=>{globalThis.__receiptRelease=()=>resolve(digest(...args));});}
                        return digest(...args);
                      }});
                      const actual=V4ManagementReceipt.inspect;
                      globalThis.V4ManagementReceipt={inspect(...args){const p=actual(...args);globalThis.__receiptPending=p;return p;}};
                    }""")
                async def release():
                    await evaluate('async()=>{globalThis.__receiptRelease();await globalThis.__receiptPending;await Promise.resolve();}')
                stage(CASES[0])
                await load()
                source_before = await evaluate('JSON.stringify([V4_MANAGEMENT_SNAPSHOT,V4_MANAGEMENT_CURRENT_SNAPSHOT,V4_MANAGEMENT_RECEIPT_RAW])')
                await select();await status('recorded_advice')
                await expect(page.locator('#receipt-content')).to_be_visible()
                fields=await page.locator('#receipt-fields').inner_text()
                expected_values=[proposal['proposed']['goalContribution'],proposal['proposed']['responsibilitySuggestion'],binding['base_revision'],observed['observed_commit'],original['metadata']['revision'],observed['observation_time'],original['metadata']['observedAt'],binding['proposal_sha256'],binding['selection_sha256'],binding['review_body_sha256'],observed['input_hashes']['comment_body_raw']]+task['acceptance']
                require(all(value in fields for value in expected_values),'original_receipt_fields_not_exact')
                expected_links=['https://github.com/oowanghuan/ai-coding-template/blob/'+binding['base_revision']+'/docs/v4/V4_WORK_PACKAGES.md','https://github.com/oowanghuan/ai-coding-template/commit/'+observed['observed_commit'],binding['review_ref'],observed['comment_url'],original['metadata']['sourceUrl'],'https://github.com/oowanghuan/ai-coding-template/blob/'+original['metadata']['revision']+'/docs/v4/evidence/management-actual-registration-20261208/FINAL-REVIEW.json']
                actual_links=await page.locator('#receipt-links a').evaluate_all('(nodes)=>nodes.map(n=>n.href)')
                require(actual_links==expected_links,'original_receipt_links_not_exact')
                require('责任确认与交付检查尚待处理' in await page.locator('#receipt-status').inner_text(),'record_not_assignment')
                result['receipt_original_refs_verified']=True
                result['passed'].append(CASES[0])
                stage(CASES[1])
                expected_evidence=['https://github.com/oowanghuan/ai-coding-template/blob/'+original['metadata']['revision']+'/'+quote(ref,safe=";/?:@&=+$,#-_.!~*'()") if ref.startswith('docs/') else ref for ref in task['progress']['evidence_refs']]
                for kind,extra in [('responsibility',[proposal['proposed']['responsibilitySuggestion']]),('delivery',task['acceptance']+expected_evidence)]:
                    await page.locator('#receipt-'+kind).click()
                    await expect(page.locator('#receipt-handoff')).to_be_visible()
                    handoff=await page.locator('#receipt-handoff').text_content()
                    result.setdefault('handoffs',{})[kind]=dict(sha256=sha(handoff.encode()),content_utf8=handoff,submitted=False)
                    if kind=='delivery':
                        result['expected_delivery_evidence']=expected_evidence
                        require(handoff.split('原证据引用（尚待逐件检查）：\n',1)[-1].splitlines()==expected_evidence,'delivery_evidence_urls_not_exact')
                    require(all(x in handoff for x in [identity,binding['base_revision'],observed['observed_commit'],original['metadata']['revision'],binding['review_ref'],observed['comment_url'],'未提交、未指派、未授权、未验收']+extra),'handoff_original_and_pending')
                    require('尚未提交' in await page.locator('#receipt-handoff-status').inner_text(),'handoff_claims_submission')
                require(await evaluate('JSON.stringify([V4_MANAGEMENT_SNAPSHOT,V4_MANAGEMENT_CURRENT_SNAPSHOT,V4_MANAGEMENT_RECEIPT_RAW])')==source_before,'source_mutated')
                await page.locator('#receipt-title').scroll_into_view_if_needed()
                screenshot=await page.screenshot(type='jpeg',quality=65,full_page=False)
                require(len(screenshot)<=150000,'screenshot_bound')
                result['screenshot']=dict(stage='actual_historical_receipt_and_pending_handoff',mime='image/jpeg',page_only=True,viewport=dict(width=1280,height=1000),byte_count=len(screenshot),sha256=sha(screenshot),data_base64=base64.b64encode(screenshot).decode())
                result['passed'].append(CASES[1])
                stage(CASES[2])
                await page.locator('#management-close').click();await select('wp303-native-first-delivery');await refused('wrong_task')
                require(not await page.locator('#receipt-fields').text_content() and not await page.locator('#receipt-handoff').text_content(),'other_task_retained_advice')
                result['passed'].append(CASES[2])
                stage(CASES[3])
                for mode,wanted in [('tamper','conflicting_receipt'),('missing','missing_receipt'),('partial','partial_receipt')]:
                    await load()
                    await evaluate("""mode=>{
                      if(mode==='tamper')globalThis.V4_MANAGEMENT_RECEIPT_RAW+=' ';
                      else if(mode==='missing')delete globalThis.V4_MANAGEMENT_RECEIPT_RAW;
                      else {const b=JSON.parse(V4_MANAGEMENT_RECEIPT_RAW);delete b.captureReviewRaw;globalThis.V4_MANAGEMENT_RECEIPT_RAW=JSON.stringify(b);}
                    }""",mode)
                    await select();await refused(wanted)
                result['passed'].append(CASES[3])
                stage(CASES[4])
                await load();await evaluate("V4_MANAGEMENT_SNAPSHOT.ledgerText+='\\n'");await select();await refused('conflicting_source')
                await load();await select();await status('recorded_advice')
                await evaluate("V4_MANAGEMENT_SNAPSHOT.metadata.ledgerSha256='a'.repeat(64)")
                await page.locator('#receipt-responsibility').click()
                await expect(page.locator('#receipt-content')).to_be_hidden()
                require('来源已变化或过期' in await page.locator('#receipt-status').inner_text(),'changed_source_handoff_not_invalidated')
                await load()
                await evaluate("""()=>{const Real=Date,at=Real.parse(V4_MANAGEMENT_SNAPSHOT.metadata.observedAt)+86400001;globalThis.Date=class extends Real{constructor(...args){super(...(args.length?args:[at]));}static now(){return at;}};}""")
                await select();await refused('stale_source')
                await load();await select();await status('recorded_advice')
                await evaluate('Date.now=()=>Date.parse(V4_MANAGEMENT_SNAPSHOT.metadata.observedAt)+86400001')
                await page.locator('#receipt-delivery').click();await expect(page.locator('#receipt-handoff')).to_be_hidden();await expect(page.locator('#receipt-delivery')).to_be_disabled()
                result['passed'].append(CASES[4])
                stage(CASES[5])
                await load();await evaluate("Object.defineProperty(globalThis,'crypto',{configurable:true,value:undefined})");await select();await refused('unverifiable_receipt')
                result['passed'].append(CASES[5])
                stage(CASES[6])
                # Case A: closing during the real digest must not restore fields.
                await load();await gate();await select();await expect(page.locator('#receipt-content')).to_be_hidden()
                await page.locator('#management-close').click();await release()
                await expect(page.locator('#management-detail')).not_to_be_visible();await expect(page.locator('#receipt-content')).to_be_hidden()
                require(not await page.locator('#receipt-fields').text_content(),'late_closed_result_adopted')
                # Case B: original task digest cannot override newly selected other task.
                await load();await gate();await select();await page.locator('#management-close').click()
                await evaluate('()=>{globalThis.__oldReceiptPending=globalThis.__receiptPending;}')
                await select('wp303-native-first-delivery');await refused('wrong_task')
                await evaluate('async()=>{__receiptRelease();await __oldReceiptPending;await Promise.resolve();}')
                await refused('wrong_task')
                # Case C: exact source changed while digest pending rejects the old result.
                await load();await gate();await select();await evaluate("V4_MANAGEMENT_SNAPSHOT.metadata.ledgerSha256='a'.repeat(64)");await release()
                await expect(page.locator('#receipt-content')).to_be_hidden()
                require('来源在核对期间变化' in await page.locator('#receipt-status').inner_text(),'async_source_drift_adopted')
                result['passed'].append(CASES[6])
                stage(CASES[7])
                await load();await page.set_viewport_size(dict(width=320,height=800));await select();await status('recorded_advice');await page.locator('#receipt-delivery').click()
                require(await evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'receipt_mobile_page_overflow')
                require(await page.locator('#management-detail').evaluate('(n)=>n.getBoundingClientRect().width<=innerWidth && n.scrollWidth<=n.clientWidth+1'),'receipt_mobile_dialog_overflow')
                result['passed'].append(CASES[7])
                stage(CASES[8])
                await page.set_viewport_size(dict(width=1280,height=1000));await load()
                await page.locator('#proposal-task').select_option(identity)
                await page.locator('#proposal-goal').fill('连接原建议登记与后续责任确认。')
                await page.locator('#proposal-responsibility').fill('Lead 核对当前来源，Reviewer 核对原证据；不是实际派单。')
                await page.locator('#proposal-acceptance').fill('')
                await page.locator('#management-proposal-form button[type="submit"]').click()
                await expect(page.locator('#proposal-preview')).to_be_visible()
                draft=json.loads(await page.locator('#proposal-result').text_content())
                require(draft['subject']['sourceRevision']==original['metadata']['revision'] and draft['subject']['ledgerSha256']==original['metadata']['ledgerSha256'],'proposal_uses_stale_source')
                require(draft['submissionStatus']=='not_submitted' and all(draft[k] is False for k in ('registered','assigned','accepted','executionAuthorized','authorityWritten','providerLive')),'proposal_authority')
                await page.locator('#proposal-reconcile').click()
                await expect(page.locator('#proposal-comparison-status')).to_have_attribute('data-outcome','reviewable_preview')
                require('未登记' in await page.locator('#proposal-registration-text').text_content() or 'not_submitted' in await page.locator('#proposal-registration-text').text_content(),'preview_claims_actual_registration')
                await page.locator('#proposal-goal').fill('改过的建议');await expect(page.locator('#proposal-comparison')).to_be_hidden();await expect(page.locator('#proposal-reconcile')).to_be_disabled()
                result['passed'].append(CASES[8])
            finally:
                await context.close()
        finally:
            await browser.close();result['browser_closed']=True


def main():
    global STAGE
    require(len(sys.argv) == 2 and re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'fixed_pin_required')
    pin = sys.argv[1]
    require(os.getpid() == 1 and os.getuid() == 65534 and sys.platform == 'linux', 'admitted_container_entry')
    frozen(pin)
    FIXTURES.mkdir(exist_ok=False)
    result = dict(format='v4-management-receipt-validation-result/1', expected=list(CASES), passed=[],
        browser_closed=False, success=False, cleanup_confirmed=False, input_hashes_unchanged=False,
        remaining_children_gone=False, provider_live=False, engineering_accepted=False,
        original_host_volume_accessed=False, host_service_started=False,
        chromium_inner_sandbox_enabled=False, unexpected_requests=[], page_errors=[], download_count=0)
    try:
        stage('node-contracts')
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
