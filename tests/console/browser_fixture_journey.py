"""Prepared native-browser stages, NOT_RUN; no browser/server is started here.

A separately admitted harness owns Page/context/browser lifetime and the fixed
launcher lifecycle. Use actual served assets, native fetch and DOM clicks, with
no interception, custom Origin headers or replacement controller responses.
Run first_binding_with_browser_generated_origin from browser_handshake_cases
before these stages. The harness must independently retain original Store and
input-chain observations and close its browser before the launcher exits.

The stages deliberately stop at trusted intervention points: after registration
the harness must provide the separately approved original authorization request;
after browser confirmation it must explicitly bind the reviewed fixed execution
dependency. No helper constructs a grant, directly creates a process, supplies
an oracle, signs anything, or claims an environment flag establishes admission.
The third stage explicitly requests execution through the page; in a future
admitted harness this must run the actual fixed synthetic runner.
"""
import json
import re


async def _click(page, origin, button, action):
    assert re.fullmatch(r'http://127\.0\.0\.1:[1-9][0-9]{3,4}', origin)
    assert 1024 <= int(origin.rsplit(':', 1)[1]) <= 65535
    assert await page.evaluate('location.origin') == origin
    def matches(response):
        request = response.request
        if response.url != origin + '/api/flow' or request.method != 'POST':
            return False
        return json.loads(request.post_data).get('action') == action
    async with page.expect_response(matches) as pending:
        await page.locator('#' + button).click()
    response = await pending.value
    assert response.status == 200
    headers = await response.request.all_headers()
    assert headers.get('origin') == origin
    result = await response.json()
    assert result['ok'] is True
    await page.wait_for_function("!document.getElementById('flow-refresh').disabled")
    for selector in ('#flow-message', '#flow-execution-message', '#flow-quality-message'):
        message = await page.locator(selector).text_content()
        assert not any(message.startswith(prefix) for prefix in
                       ('未取得可核验', '无法确认', '未取得可核对', '质量记录缺失', '显示更新失败'))
    # Never return/log request headers: the bearer is a local capability.
    return result['result']


async def draft_and_register_fixed_document(page, *, origin):
    """UI input is task intent only, never output content or an acceptance pin."""
    await page.locator('[data-tab="task-flow"]').click()
    await page.locator('#flow-goal').fill('Write a welcoming introduction')
    await page.locator('#flow-paths').select_option('docs/welcome.md')
    await page.locator('#flow-positive').fill('Describe the project in one paragraph')
    await page.locator('#flow-negative').fill('Do not change any executable or configuration')
    draft = await _click(page, origin, 'flow-preview', 'draft')
    assert draft['registration']['status'] == 'absent'
    assert draft['authorization']['receipt_status'] == 'absent'
    assert draft['allowed_paths'] == ['docs/welcome.md']
    registered = await _click(page, origin, 'flow-register', 'register')
    assert registered['handle'] == draft['handle']
    assert registered['registration']['operation_id'] == draft['registration']['operation_id']
    assert registered['registration']['status'] == 'committed'
    assert registered['authorization']['receipt_status'] == 'absent'
    assert registered['registration']['operation_id'] in await page.locator('#flow-result').text_content()
    assert await page.locator('#flow-execute').is_disabled()
    return dict(case='native_ui_draft_register', handle=registered['handle'],
                registration_operation_id=registered['registration']['operation_id'],
                engineering_accepted=False)


async def confirm_previously_supplied_authorization(page, *, origin, handle, operation_id):
    """Caller has supplied the ORIGINAL request through trusted launcher API."""
    status = await _click(page, origin, 'flow-refresh', 'status')
    assert status['handle'] == handle
    assert status['authorization']['operation_id'] == operation_id
    assert status['authorization']['input_available'] is True
    authorized = await _click(page, origin, 'flow-authorize', 'authorize')
    assert authorized['handle'] == handle
    assert authorized['authorization']['operation_id'] == operation_id
    assert authorized['authorization']['receipt_status'] == 'committed'
    assert authorized['authorization']['current_state'] == 'granted'
    assert operation_id in await page.locator('#flow-result').text_content()
    # An approval receipt does not configure the execution dependency.
    assert await page.locator('#flow-execute').is_disabled()
    return dict(case='native_ui_existing_finite_approval', handle=handle,
                authorization_operation_id=operation_id, engineering_accepted=False)


async def execute_bound_fixture_and_read_export(page, *, origin, handle):
    """Caller admitted and bound the exact fixture; real runner is required."""
    ready = await _click(page, origin, 'flow-execution-refresh', 'execution-status')
    assert ready['handle'] == handle and ready['can_execute'] is True
    exported = await _click(page, origin, 'flow-execute', 'execute-fixture')
    assert exported['handle'] == handle and exported['stage'] == 'exported'
    assert exported['delivery']['exported'] is True
    assert exported['can_execute'] is False and exported['engineering_accepted'] is False
    assert exported['provider_live'] is False
    assert '已导出成果记录' in await page.locator('#flow-execution-result').text_content()
    await _click(page, origin, 'flow-refresh', 'status')
    quality = await _click(page, origin, 'flow-quality-refresh', 'quality-status')
    assert quality['engineering_acceptance'] == 'not_verified'
    assert quality['authority_written'] is False and quality['provider_live'] is False
    assert quality['stages']['export']['state'] == 'recorded'
    assert quality['stages']['export']['verified'] is False
    assert all(quality['stages'][key]['state'] == 'missing'
               for key in ('capsule', 'plan', 'collector', 'gate'))
    await page.wait_for_function("document.getElementById('flow-quality-result').textContent.includes('未独立核验')")
    assert await page.locator('#flow-execute').is_disabled()
    return dict(case='native_ui_fixed_execution_export', handle=handle,
                export_sha256=exported['delivery']['sha256'],
                engineering_accepted=False, quality_verified=False)
