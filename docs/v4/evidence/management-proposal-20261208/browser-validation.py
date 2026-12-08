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
FIXTURES = Path('/tmp/management-proposal-fixtures')
NODE = Path('/usr/local/lib/python3.12/dist-packages/playwright/driver/node')
NODE_SHA = 'c8c5721679d8d1a09e9987e345d5f9a64899bb85f7a384783ba8a93e6e62348a'
PAGE_FILES = ('management.html', 'management.js', 'management.css',
              'management-model.js', 'management-snapshot.js', 'management-proposal.js', 'styles.css')
CASES = ('initial_goal_and_finite_plan', 'task_filter_and_search',
         'task_detail_responsibility_acceptance_next', 'source_and_observation_provenance',
         'missing_stale_and_conflict', 'literal_text_and_safe_links',
         'narrow_viewport_no_page_overflow', 'separate_management_and_resource_navigation',
         'original_task_proposal_preview_and_exact_download', 'changed_input_invalidates_export_and_clear')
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


def snapshot():
    raw = (ASSETS / 'management-snapshot.js').read_text()
    prefix = 'globalThis.V4_MANAGEMENT_SNAPSHOT = '
    require(raw.count(prefix) == 1, 'fixed_snapshot_assignment')
    value, end = json.JSONDecoder().raw_decode(raw.split(prefix, 1)[1])
    require(raw.split(prefix, 1)[1][end:].strip() == ';', 'snapshot_tail')
    return value


def fragment(value):
    text = value['ledgerText']
    require(text.count('<!-- v4-continuation-ready:v1 -->') == 1, 'one_ready_fragment')
    return json.JSONDecoder().raw_decode(text.split('```json', 1)[1].lstrip())[0]


def negative_fixture(name, original, modify):
    require(name in ('missing-stale', 'literal-xss'), 'fixed_negative_name')
    destination = FIXTURES / name
    destination.mkdir(exist_ok=False)
    for filename in PAGE_FILES:
        (destination / filename).write_bytes((ASSETS / filename).read_bytes())
    value = copy.deepcopy(original)
    data = fragment(value)
    modify(value, data)
    value['ledgerText'] = '<!-- v4-continuation-ready:v1 -->\n```json\n' + json.dumps(data, ensure_ascii=False) + '\n```\n<!-- /v4-continuation-ready -->'
    # Explicitly synthetic negative input; no claim that these bytes are the
    # historical source or a new authority. Production input remains unchanged.
    value['metadata']['ledgerSha256'] = sha(value['ledgerText'].encode())
    encoded = json.dumps(value, ensure_ascii=False).replace('<', '\\u003c')
    (destination / 'management-snapshot.js').write_text('globalThis.V4_MANAGEMENT_SNAPSHOT = ' + encoded + ';\n')
    return destination / 'management.html'


def run_node(result):
    require(NODE.is_file() and not NODE.is_symlink() and sha(NODE.read_bytes()) == NODE_SHA,
            'actual_cached_node_pin')
    completed = subprocess.run([str(NODE), '--jitless', '/input/tests/console/test_management_proposal.js'],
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
    require(receipt.get('format') == 'v4-management-proposal-tests/1'
            and names == contract['node_cases'] and len(names) == len(set(names))
            and all(row.get('passed') is True for row in case_rows)
            and receipt.get('effects') == dict(fetch=0, storage=0)
            and receipt.get('count') == receipt.get('passed') == len(contract['node_cases'])
            and receipt.get('failed') == 0, 'exact_node_case_results')
    require(receipt.get('sourceHashes') == {key: sha((ASSETS / name).read_bytes())
            for key, name in [('model', 'management-model.js'), ('proposal', 'management-proposal.js'), ('snapshot', 'management-snapshot.js')]},
            'node_source_hashes')
    result['node'].update(receipt)
    result['node']['cases'] = names


async def journey(result):
    global STAGE
    from playwright.async_api import async_playwright, expect
    original = snapshot()
    data = fragment(original)
    require(len(data['items']) == 32 and data['goal_review']['assessment'] == 'incomplete',
            'fixed_real_source_expectation')
    require(sum(i['status'] == 'done' for i in data['items']) == 27, 'fixed_finite_done_count')
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True, chromium_sandbox=False, timeout=20000)
        try:
            result['browser_version'] = browser.version
            context = await browser.new_context(service_workers='block', accept_downloads=True,
                                                viewport=dict(width=1280, height=1000))
            context.set_default_timeout(8000)
            try:
                page = await context.new_page()
                download_window = {'active': False}
                def request_seen(request):
                    # Frozen assets and owned negative-fixture file pages only;
                    # no request to external services, localhost API or Store.
                    allowed = request.url.startswith(ASSETS.as_uri() + '/') or request.url.startswith(FIXTURES.as_uri() + '/')
                    allowed = allowed or (download_window['active'] and request.method == 'GET' and request.url.startswith('blob:null/'))
                    if not allowed:
                        result['unexpected_requests'].append(dict(method=request.method, scheme=request.url.split(':', 1)[0]))
                context.on('request', request_seen)
                page.on('download', lambda _: result.__setitem__('download_count', result['download_count'] + 1))
                page.on('pageerror', lambda error: result['page_errors'].append(str(error)[:1024]))
                STAGE = 'initial-page'
                await page.goto((ASSETS / 'management.html').as_uri(), wait_until='load')
                await expect(page.locator('#management-content')).to_be_visible()
                await expect(page.locator('#management-project')).to_have_text('oowanghuan/ai-coding-template')
                require(bool((await page.locator('#management-goal-title').inner_text()).strip()), 'goal_missing')
                await expect(page.locator('#management-assessment')).to_have_text('完整产品尚未验收')
                await expect(page.locator('#management-filter')).to_have_value('ready')
                await expect(page.locator('#management-tasks article')).to_have_count(1)
                require(await page.locator('#management-tasks article').get_attribute('data-task-id') == 'wp303-console-attention', 'default_ready_task')
                require('32' in await page.locator('#management-task-count').inner_text(), 'finite_count_missing')
                require('不是全产品完成率' in await page.locator('body').inner_text(), 'finite_scope_missing')
                result['passed'].append(CASES[0])
                STAGE = 'filter-search'
                await page.locator('#management-filter').select_option('blocked')
                await expect(page.locator('#management-tasks article')).to_have_count(4)
                await page.locator('#management-search').fill('wp303-native-first-delivery')
                await expect(page.locator('#management-tasks article')).to_have_count(1)
                require('阻塞' in await page.locator('#management-tasks').inner_text(), 'blocking_reason_missing')
                await page.locator('#management-search').fill('definitely-no-such-task')
                await expect(page.locator('#management-no-tasks')).to_be_visible()
                await page.locator('#management-search').fill('')
                await page.locator('#management-filter').select_option('ready')
                result['passed'].append(CASES[1])
                STAGE = 'task-detail'
                await page.locator('#management-tasks article button').click()
                await expect(page.locator('#management-detail')).to_be_visible()
                detail = await page.locator('#management-detail-fields').inner_text()
                require(all(x in detail for x in ('Project Lead', '验收条件', '下一步', 'SOURCE-only', '未记录任务到上位目标')), 'detail_fields_missing')
                await page.locator('#management-close').click()
                result['passed'].append(CASES[2])
                STAGE = 'provenance'
                source = await page.locator('#management-provenance').inner_text()
                require(all(original['metadata'][k] in source for k in ('revision', 'observedAt', 'ledgerSha256')), 'provenance_drift')
                require('不是产品 Store' in source, 'authority_source_blended')
                require(await page.locator('#management-source-links a').first.get_attribute('href') == original['metadata']['sourceUrl'], 'source_link_drift')
                result['passed'].append(CASES[3])
                STAGE = 'missing-stale-conflict'
                def missing(value, rows):
                    value['metadata']['observedAt'] = '2000-01-01T00:00:00Z'
                    row = next(i for i in rows['items'] if i['id'] == 'wp303-console-attention')
                    row.update(status='done', state='in_progress', owner_role='', next_action='')
                    for gap in rows['goal_review']['gaps']:
                        gap['task_ids'] = [identity for identity in gap['task_ids'] if identity != row['id']]
                negative = negative_fixture('missing-stale', original, missing)
                await page.goto(negative.as_uri(), wait_until='load')
                await expect(page.locator('#management-content')).to_be_visible()
                require('超过 24 小时' in await page.locator('#management-warnings').inner_text(), 'stale_not_shown')
                await page.locator('#management-filter').select_option('unknown')
                await expect(page.locator('#management-tasks article[data-task-id="wp303-console-attention"]')).to_have_count(1)
                require('目标关联未补齐' in await page.locator('#management-tasks').inner_text(), 'missing_goal_hidden')
                require('信息待核对' in await page.locator('#management-tasks').inner_text(), 'state_conflict_hidden')
                result['passed'].append(CASES[4])
                STAGE = 'literal-xss'
                payload = '<img src="https://invalid.example/x" onerror="globalThis.__V4_XSS=1"><script>globalThis.__V4_XSS=1</script>'
                def hostile(value, rows):
                    row = next(i for i in rows['items'] if i['id'] == 'wp303-console-attention')
                    row['owner_role'] = payload; row['next_action'] = payload
                    row['acceptance'] = [payload]
                    row['progress']['evidence_refs'] = ['javascript:globalThis.__V4_XSS=1']
                negative = negative_fixture('literal-xss', original, hostile)
                await page.goto(negative.as_uri(), wait_until='load')
                await expect(page.locator('#management-content')).to_be_visible()
                await page.locator('#management-filter').select_option('unknown')
                await page.locator('#management-search').fill('wp303-console-attention')
                require(payload in await page.locator('#management-tasks').inner_text(), 'hostile_text_not_literal')
                await page.locator('#management-tasks article button').click()
                require(payload in await page.locator('#management-detail-fields').inner_text(), 'hostile_detail_not_literal')
                require(await page.locator('#management-tasks img, #management-tasks script, #management-detail img, #management-detail script, a[href^="javascript:"]').count() == 0, 'html_or_unsafe_url_injected')
                require(await page.evaluate('typeof globalThis.__V4_XSS === "undefined"'), 'xss_executed')
                await page.locator('#management-close').click()
                result['passed'].append(CASES[5])
                STAGE = 'narrow-layout'
                await page.goto((ASSETS / 'management.html').as_uri(), wait_until='load')
                await page.set_viewport_size(dict(width=320, height=800))
                await expect(page.locator('#management-content')).to_be_visible()
                require(await page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'page_horizontal_overflow')
                result['passed'].append(CASES[6])
                STAGE = 'data-separation'
                require(await page.locator('nav a[href="index.html"]').count() == 1, 'resource_navigation_missing')
                index = (ASSETS / 'index.html').read_text()
                require('management-snapshot.js' not in index and 'management-model.js' not in index, 'resource_page_data_blended')
                require(await page.evaluate('typeof globalThis.V4Model === "undefined" && location.hash === ""'), 'resource_model_or_capability_in_management')
                require(not result['unexpected_requests'] and not result['page_errors'], 'unexpected_requests_or_errors')
                result['passed'].append(CASES[7])
                STAGE = 'original-task-proposal-preview'
                await page.set_viewport_size(dict(width=1280, height=1000))
                source_before = await page.evaluate('JSON.stringify(globalThis.V4_MANAGEMENT_SNAPSHOT)')
                await page.locator('#management-tasks article button').click()
                await page.locator('#management-propose-task').click()
                await expect(page.locator('#proposal-task')).to_have_value('wp303-console-attention')
                goal_advice = '将原任务关联到完整研发管理旅程；只读页面完成后仍需实际分工与交付检查。'
                role_advice = '建议 Project Lead 编排原计划，Reviewer 独立核对准确成果；不指定执行账号。'
                await page.locator('#proposal-goal').fill(goal_advice)
                await page.locator('#proposal-responsibility').fill(role_advice)
                await page.locator('#proposal-acceptance').fill('')
                await page.locator('#management-proposal-form button[type="submit"]').click()
                await expect(page.locator('#proposal-preview')).to_be_visible()
                preview = await page.locator('#proposal-preview').inner_text()
                require(all(part in preview for part in (goal_advice, role_advice, '原验收标准保持不变', '尚未提交')), 'human_readable_proposal_preview')
                await expect(page.locator('#proposal-download')).to_be_enabled()
                require(not await page.locator('#proposal-raw').evaluate('(node) => node.open'), 'raw_json_not_initially_collapsed')
                await page.locator('#proposal-preview').scroll_into_view_if_needed()
                screenshot = await page.screenshot(type='jpeg', quality=65, full_page=False)
                require(len(screenshot) <= 150000, 'fixed_proposal_screenshot_bound')
                result['screenshot'] = dict(mime='image/jpeg', stage='human_readable_proposal_preview',
                    viewport=dict(width=1280, height=1000), sha256=sha(screenshot),
                    byte_count=len(screenshot), page_only=True,
                    data_base64=base64.b64encode(screenshot).decode('ascii'))
                await page.locator('#proposal-raw summary').click()
                await expect(page.locator('#proposal-result')).to_be_visible()
                preview_json = await page.locator('#proposal-result').inner_text()
                draft = json.loads(preview_json)
                require(draft['format'] == 'v4-management-proposal/1' and draft['status'] == 'draft'
                        and draft['submissionStatus'] == 'not_submitted', 'proposal_not_draft')
                require(all(draft.get(key) is False for key in ('registered', 'assigned', 'accepted',
                        'executionAuthorized', 'authorityWritten', 'providerLive')), 'proposal_claims_authority')
                require(not any(key in draft for key in ('actor', 'assignment', 'signature', 'decision',
                        'operationId', 'command', 'store')), 'proposal_injected_authority_fields')
                subject = draft['subject']; metadata = original['metadata']
                original_task = next(row for row in data['items'] if row['id'] == 'wp303-console-attention')
                require(subject['project'] == metadata['project'] and subject['taskId'] == original_task['id']
                        and subject['wpId'] == original_task['wp_id']
                        and subject['sourceRevision'] == metadata['revision']
                        and subject['ledgerSha256'] == metadata['ledgerSha256']
                        and subject['sourceUrl'] == metadata['sourceUrl']
                        and subject['sourceObservedAt'] == metadata['observedAt'], 'proposal_subject_drift')
                retained = subject['originalTask']
                for public, raw_name in [('id', 'id'), ('wpId', 'wp_id'), ('status', 'status'),
                        ('state', 'state'), ('ownerRole', 'owner_role'), ('acceptance', 'acceptance'),
                        ('dependencies', 'depends_on'), ('nextAction', 'next_action'), ('updatedAt', 'updated_at')]:
                    require(retained[public] == original_task[raw_name], 'original_task_field_drift_' + public)
                require(retained['authorization'] == dict(reference=original_task['authorization_ref'],
                        expiresAt=original_task['authorization_expires_at']), 'original_authorization_changed')
                require(draft['proposed'] == dict(goalContribution=goal_advice,
                        responsibilitySuggestion=role_advice, acceptanceAdditions=[]), 'proposal_advice_changed')
                require(draft['goalReference']['path'] == 'docs/v4/V4_CHARTER.md'
                        and draft['goalReference']['revision'] == metadata['revision']
                        and draft['goalReference']['relationship'] == 'proposed_not_registered'
                        and draft['registration']['status'] == 'not_submitted'
                        and draft['registration']['taskLedger'] == 'docs/v4/V4_WORK_PACKAGES.md'
                        and draft['registration']['eventLedger'] == 'https://github.com/oowanghuan/ai-coding-template/issues/3',
                        'proposal_registration_route_changed')
                STAGE = 'exact-proposal-download'
                download_window['active'] = True
                try:
                    async with page.expect_download() as downloading:
                        await page.locator('#proposal-download').click()
                    downloaded = await downloading.value
                    require(downloaded.suggested_filename == 'v4-management-proposal.json'
                            and await downloaded.failure() is None, 'unexpected_proposal_download')
                    output = FIXTURES / 'proposal.json'
                    await downloaded.save_as(str(output))
                finally:
                    download_window['active'] = False
                artifact = output.read_bytes()
                require(0 < len(artifact) <= 65536 and artifact == (preview_json + '\n').encode(),
                        'download_bytes_differ_from_preview')
                require(json.loads(artifact) == draft and result['download_count'] == 1, 'proposal_download_not_exact')
                result['downloaded_proposal'] = dict(sha256=sha(artifact), byte_count=len(artifact),
                    content_utf8=artifact.decode(), original_task_and_source_verified=True,
                    registration_status='not_submitted', no_authority_written=True)
                require(await page.evaluate('JSON.stringify(globalThis.V4_MANAGEMENT_SNAPSHOT)') == source_before,
                        'proposal_changed_source_snapshot')
                result['passed'].append(CASES[8])
                STAGE = 'changed-input-invalidates-export'
                edited_advice = goal_advice + ' 本次修改必须重新预览。'
                await page.locator('#proposal-goal').fill(edited_advice)
                await expect(page.locator('#proposal-download')).to_be_disabled()
                await expect(page.locator('#proposal-preview')).to_be_hidden()
                await expect(page.locator('#proposal-raw')).to_be_hidden()
                require(await page.locator('#proposal-result').text_content() == '', 'old_preview_retained')
                # Bypassing the disabled button cannot resurrect the invalidated
                # internal draft. No second download or source mutation allowed.
                await page.evaluate("document.getElementById('proposal-download').disabled=false;document.getElementById('proposal-download').click()")
                await page.wait_for_timeout(100)
                require(result['download_count'] == 1, 'invalidated_draft_was_downloaded')
                await page.locator('#management-proposal-form button[type="submit"]').click()
                await expect(page.locator('#proposal-preview')).to_be_visible()
                updated = json.loads(await page.locator('#proposal-result').text_content())
                require(updated['proposed']['goalContribution'] == edited_advice and updated != draft,
                        'edited_input_did_not_make_new_preview')
                await page.locator('#proposal-clear').click()
                await expect(page.locator('#proposal-download')).to_be_disabled()
                await expect(page.locator('#proposal-preview')).to_be_hidden()
                await expect(page.locator('#proposal-raw')).to_be_hidden()
                for identifier in ('proposal-goal', 'proposal-responsibility', 'proposal-acceptance', 'proposal-task'):
                    await expect(page.locator('#' + identifier)).to_have_value('')
                require(await page.evaluate('JSON.stringify(globalThis.V4_MANAGEMENT_SNAPSHOT)') == source_before
                        and result['download_count'] == 1, 'clear_changed_authority_or_download_count')
                require(not result['unexpected_requests'] and not result['page_errors'], 'proposal_unexpected_effect')
                result['passed'].append(CASES[9])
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
    result = dict(format='v4-management-proposal-validation-result/1', expected=list(CASES), passed=[],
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
    require(len(raw.encode()) <= 262144, 'bounded_result')
    print(raw, flush=True)
    if not result['success']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
