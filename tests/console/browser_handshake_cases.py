"""Prepared real-browser cases, NOT RUN. No browser/service is started here.

A separately reviewed, credential-free harness must supply real Playwright Page
objects and the actual ConsoleServer serving reviewed resources at fixed origins.
The first page must have no route interception, injected headers, fetch replacement
or persisted cookies. The second must be a separate local blank-page origin with
CSP permitting this one local negative request, not the console's restrictive CSP.
The harness must inspect its controller's action log: only the positive describe
may arrive. These functions do not establish admission or create that harness.
No imports from candidate code, dependency installation or CLI auto-entry.
"""
import json
import re


def _origin(value):
    match = re.fullmatch(r'http://127\.0\.0\.1:([1-9][0-9]{0,4})', value)
    assert match and 1024 <= int(match[1]) <= 65535


async def first_binding_with_browser_generated_origin(page, *, origin, capability):
    """Actual page scripts/native fetch generate headers; no hand-set Origin."""
    _origin(origin); assert re.fullmatch('[0-9a-f]{64}', capability)
    async with page.expect_response(lambda r: r.url == origin + '/api/flow' and r.request.method == 'POST') as pending:
        await page.goto(origin + '/#v4-cap=' + capability)
    response = await pending.value
    headers = await response.request.all_headers()
    assert headers.get('origin') == origin
    assert headers.get('authorization') == 'Bearer ' + capability
    assert capability not in response.request.url
    assert capability not in headers.get('referer', '')
    assert json.loads(response.request.post_data) == dict(action='describe', payload={})
    assert response.status == 200
    await page.wait_for_function("document.getElementById('flow-connection').textContent.startsWith('操作项目：')")
    assert await page.evaluate('location.hash') == ''
    # Do not return raw headers, URLs or logs containing the synthetic capability.
    return dict(case='first_native_fetch_binding', origin_matches=True, status=200, fragment_removed=True)


async def null_origin_policy_is_rejected(page, *, origin, capability):
    """Browser derives null from no-referrer; even the valid capability fails."""
    _origin(origin); assert re.fullmatch('[0-9a-f]{64}', capability)
    assert await page.evaluate('location.origin') == origin
    async with page.expect_response(lambda r: r.url == origin + '/api/flow' and r.request.method == 'POST') as pending:
        status = await page.evaluate('''async ({origin,capability}) => {
          const r=await fetch(origin+'/api/flow',{method:'POST',mode:'same-origin',
            credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',
            headers:{'Content-Type':'application/json','Authorization':'Bearer '+capability},
            body:JSON.stringify({action:'describe',payload:{}})});
          return r.status;
        }''', dict(origin=origin, capability=capability))
    response = await pending.value
    assert (await response.request.all_headers()).get('origin') == 'null'
    assert response.status == status == 403
    return dict(case='browser_null_origin_rejected', status=403)


async def foreign_origin_is_rejected(page, *, target_origin, foreign_origin):
    """Native no-cors simple POST reaches exact-Origin gate without a preflight.

    It deliberately has no capability. Fetch metadata and exact Origin remain
    rejection gates; existing transport unit cases separately cover wrong Origin
    with a valid capability. No request header is forged here.
    """
    _origin(target_origin); _origin(foreign_origin); assert target_origin != foreign_origin
    await page.goto(foreign_origin + '/')
    async with page.expect_response(lambda r: r.url == target_origin + '/api/flow' and r.request.method == 'POST') as pending:
        await page.evaluate('''async origin => {
          await fetch(origin+'/api/flow',{method:'POST',mode:'no-cors',credentials:'omit',
            referrerPolicy:'origin',body:JSON.stringify({action:'describe',payload:{}})});
        }''', target_origin)
    response = await pending.value
    assert (await response.request.all_headers()).get('origin') == foreign_origin
    assert response.status == 403
    return dict(case='browser_foreign_origin_rejected', status=403)
