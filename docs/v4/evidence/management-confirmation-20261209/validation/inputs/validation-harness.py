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
FIXTURES = Path('/tmp/management-followup-fixtures')
NODE = Path('/usr/local/lib/python3.12/dist-packages/playwright/driver/node')
NODE_SHA = 'c8c5721679d8d1a09e9987e345d5f9a64899bb85f7a384783ba8a93e6e62348a'
PAGE_FILES = ('management.html', 'management.js', 'management.css', 'management-model.js', 'management-snapshot.js', 'management-proposal.js', 'management-current-snapshot.js', 'management-reconcile.js', 'management-receipt.js', 'management-receipt-data.js', 'styles.css')
CASES = ('actual_followup_original_refs_and_five_criteria', 'missing_tampered_followup_has_no_success_card', 'async_followup_clear_and_historical_handoff')
STAGE = 'entry'


def stage(name):
    global STAGE
    require(name in ('node-contracts',) + CASES, 'fixed_progress_stage')
    STAGE = name
    print(json.dumps(dict(format='v4-management-followup-validation-progress/1',stage=name)),flush=True)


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
    require(sha(raw.encode())=='4f95c8da8a5a272838bdc8127c9b3c2aa70c081ac0bd2de3455932488a21be38','exact_v2_bundle')
    followup=json.loads(bundle['followupRaw'])
    lead,delivery,record,observation,review=(json.loads(followup[k]) for k in ('leadRaw','deliveryRaw','recordRaw','observationRaw','finalReviewRaw'))
    from datetime import datetime,timedelta
    fixed_now=datetime.now().astimezone().isoformat()
    require(datetime.fromisoformat(original['metadata']['observedAt'])<datetime.fromisoformat(fixed_now)<datetime.fromisoformat(original['metadata']['observedAt'])+timedelta(hours=24),'original_window_not_renewed')
    require(datetime.fromisoformat(fixed_now)>datetime.fromisoformat(review['reviewed_at']),'actual_now_after_review')
    result['browser_actual_now']=fixed_now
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
                async def cleared():
                    await expect(page.locator('#receipt-followup')).to_be_hidden()
                    for suffix in ('fields','links','coverage','status','source','next'):
                        require(not await page.locator('#receipt-followup-'+suffix).text_content(),'followup_residue_'+suffix)
                stage(CASES[0])
                await load();await select();await status('recorded_advice')
                await expect(page.locator('#receipt-followup')).to_be_visible()
                fields=await page.locator('#receipt-followup-fields').inner_text()
                expected=[lead['actor_identity'],lead['actor_role'],lead['decision'],delivery['decision'],lead['confirmed_at'],delivery['checked_at'],observation['observed_at'],review['reviewed_at'],observation['registered_commit'],lead['presentation_source_commit'],sha(followup['leadRaw'].encode()),sha(followup['deliveryRaw'].encode())]
                result['followup_fields_observed']=fields
                require(all(x in fields for x in expected),'followup_fields_original')
                source=await page.locator('#receipt-followup-source').inner_text()
                require(all(x in source for x in [lead['source_revision'],original['metadata']['revision'],'不会刷新快照','实时远端状态']),'followup_source_layers')
                prefix='https://github.com/oowanghuan/ai-coding-template/'
                expected_links=[prefix+'blob/'+lead['source_revision']+'/docs/v4/V4_WORK_PACKAGES.md',prefix+'commit/'+observation['registered_commit'],observation['comment_url'],prefix+'blob/'+observation['registered_commit']+'/docs/v4/evidence/management-confirmation-20261209/LEAD-RESPONSIBILITY.json',prefix+'blob/'+observation['registered_commit']+'/docs/v4/evidence/management-confirmation-20261209/INDEPENDENT-DELIVERY-CHECK.json']
                links=await page.locator('#receipt-followup-links a').evaluate_all('(nodes)=>nodes.map(n=>n.href)')
                require(links==expected_links,'followup_links_original')
                rows=page.locator('#receipt-followup-coverage > section');require(await rows.count()==5,'exact_five_criteria')
                labels=['仅本次固定回执范围通过','本次未评估','仅准确源码与已列测试通过','仅所选原任务回执视图通过','仅固定输入拒绝与历史待处理材料行为通过']
                coverage=[]
                for i,row in enumerate(delivery['acceptance_coverage']):
                    actual=await rows.nth(i).inner_text();coverage.append(actual)
                    require(all(x in actual for x in [str(i+1)+'. '+task['acceptance'][i],labels[i]]+row['observed']+row['not_established']),'criterion_original_scope')
                result['followup_coverage_observed']=coverage
                require('整体未验收' in await page.locator('#receipt-followup-status').inner_text(),'whole_scope_not_accepted')
                require('in_progress' in await page.locator('#receipt-followup-next').inner_text(),'original_task_not_closed')
                result['followup_original_refs_verified']=True
                await page.locator('#receipt-followup').scroll_into_view_if_needed()
                screenshot=await page.screenshot(type='jpeg',quality=65,full_page=False)
                require(len(screenshot)<=150000,'screenshot_bound')
                result['screenshot']=dict(stage='actual_followup_confirmation_and_limited_check',mime='image/jpeg',page_only=True,viewport=dict(width=1280,height=1000),byte_count=len(screenshot),sha256=sha(screenshot),data_base64=base64.b64encode(screenshot).decode())
                await page.set_viewport_size(dict(width=320,height=800))
                require(await evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'followup_page_overflow')
                geometry=await page.locator('#management-detail').evaluate('(n)=>({width:n.getBoundingClientRect().width,clientWidth:n.clientWidth,scrollWidth:n.scrollWidth,viewport:innerWidth})')
                result['mobile_dialog_geometry']=geometry
                require(geometry['width']<=geometry['viewport'] and geometry['scrollWidth']<=geometry['clientWidth']+1,'followup_dialog_overflow')
                await page.set_viewport_size(dict(width=1280,height=1000));result['passed'].append(CASES[0])
                stage(CASES[1])
                for mode,wanted in [('missing','partial_receipt'),('inner_missing','conflicting_receipt'),('tampered','conflicting_receipt')]:
                    await load()
                    await evaluate("""mode=>{const outer=JSON.parse(V4_MANAGEMENT_RECEIPT_RAW);
                      if(mode==='missing')delete outer.followupRaw;
                      else {const f=JSON.parse(outer.followupRaw);if(mode==='inner_missing')delete f.finalReviewRaw;
                        else {const r=JSON.parse(f.recordRaw);r.whole_task_accepted=true;r.new_worker_assignment=true;f.recordRaw=JSON.stringify(r);}outer.followupRaw=JSON.stringify(f);}
                      globalThis.V4_MANAGEMENT_RECEIPT_RAW=JSON.stringify(outer);
                    }""",mode)
                    await select();await refused(wanted);await cleared()
                result['passed'].append(CASES[1])
                stage(CASES[2])
                await load();await gate();await select();await cleared()
                await page.locator('#management-close').click();await release()
                await expect(page.locator('#management-detail')).not_to_be_visible();await cleared()
                await load();await gate();await select();await page.locator('#management-close').click()
                await evaluate('()=>{globalThis.__oldReceiptPending=globalThis.__receiptPending;}')
                await select('wp303-native-first-delivery');await refused('wrong_task');await cleared()
                await evaluate('async()=>{__receiptRelease();await __oldReceiptPending;await Promise.resolve();}')
                await refused('wrong_task');await cleared()
                await load();await gate();await select();await evaluate("V4_MANAGEMENT_SNAPSHOT.metadata.ledgerSha256='a'.repeat(64)");await release()
                await cleared();require('来源在核对期间变化' in await page.locator('#receipt-status').inner_text(),'async_source_change_rejected')
                await load();await select();await status('recorded_advice')
                before=await evaluate('JSON.stringify([V4_MANAGEMENT_SNAPSHOT,V4_MANAGEMENT_CURRENT_SNAPSHOT,V4_MANAGEMENT_RECEIPT_RAW])')
                for kind in ('responsibility','delivery'):
                    await page.locator('#receipt-'+kind).click();await expect(page.locator('#receipt-handoff')).to_be_visible()
                    text=await page.locator('#receipt-handoff').text_content()
                    result.setdefault('historical_handoffs',{})[kind]=dict(content_utf8=text,sha256=sha(text.encode()),submitted=False)
                    require(all(x in text for x in ['待处理材料','未提交、未指派、未授权、未验收',observed['observed_commit'],binding['review_ref']]),'historical_material_stays_pending')
                    require(observation['registered_commit'] not in text and observation['comment_url'] not in text,'historical_material_not_new_receipt')
                    require('不是本次处理回执' in await page.locator('#receipt-handoff-status').inner_text() and '没有再次提交' in await page.locator('#receipt-handoff-status').inner_text(),'no_new_handoff_submission')
                require(await evaluate('JSON.stringify([V4_MANAGEMENT_SNAPSHOT,V4_MANAGEMENT_CURRENT_SNAPSHOT,V4_MANAGEMENT_RECEIPT_RAW])')==before,'frozen_source_unchanged')
                await evaluate("V4_MANAGEMENT_SNAPSHOT.metadata.ledgerSha256='a'.repeat(64)")
                await page.locator('#receipt-delivery').click();await cleared()
                await expect(page.locator('#receipt-handoff')).to_be_hidden()
                result['passed'].append(CASES[2])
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
    result = dict(format='v4-management-followup-validation-result/1', expected=list(CASES), passed=[],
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
