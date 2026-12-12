"""SOURCE-ONLY cases: not executed; require an independently admitted boundary.

Fake controller interactions, not HTTP/browser/Store or authorization acceptance.
No sockets, files, subprocesses, credentials or providers are used by these cases.
The fixed capability is synthetic test data, never a production random token.
"""
import copy
import json
import unittest

from framework.lite.console_transport import ConsoleTransport, MAX_BODY, RESOURCE_TYPES

ORIGIN = 'http://127.0.0.1:32123'
TOKEN = '7e' * 32
HANDLE = '1a' * 16
REQUEST = dict(goal='Describe the fixture', allowed_paths=['docs/welcome.md'],
               acceptance=dict(positive=['Contains a welcome'], negative=['No code changes']))


class FakeController:
    def __init__(self):
        self.calls = []
        self.fail = None
        self.extra = None
        self.view = dict(format='lite-console-flow/1', source='synthetic_fixture',
            project_id='fixture-project', handle=HANDLE, wp_id='WP-FIXTURE',
            **copy.deepcopy(REQUEST), registration=dict(operation_id='original:register', status='absent'),
            authorization=dict(input_available=False, operation_id=None, receipt_status='absent',
                               current_state=None, expires_at=None), task_state=None, revision=0,
            consistency_error_count=0, reconciliation_required=False, writable_phase='register',
            execution_admission='not_checked', worker_execution_supported=False)

    def provide_authorization(self, **kwargs):
        raise AssertionError('No browser authorization provisioning route')

    def handle(self, action, payload):
        self.calls.append((action, copy.deepcopy(payload)))
        if action == 'register':
            self.view['registration']['status'] = 'committed'
            self.view['revision'] = 1
        if self.fail is not None:
            raise self.fail
        result = self.view  # Deliberate shared object: transport must not mutate it.
        if action == 'describe':
            result = dict(format='lite-console-flow/1', source='synthetic_fixture',
                project_id='fixture-project', allowed_paths=['docs/welcome.md'], handle=HANDLE,
                flow=self.view, worker_execution=False)
        if self.extra is not None:
            return dict(result, **self.extra)
        return result


class ConsoleTransportTests(unittest.TestCase):
    def setUp(self):
        self.controller = FakeController()
        self.resources = {path: b'public fixture asset' for path in RESOURCE_TYPES}
        self.transport = ConsoleTransport(controller=self.controller, origin=ORIGIN,
                                          capability=TOKEN, resources=self.resources)

    def headers(self, body):
        return [('Host', '127.0.0.1:32123'), ('Origin', ORIGIN),
                ('Authorization', 'Bearer ' + TOKEN), ('Content-Type', 'application/json'),
                ('Content-Length', str(len(body)))]

    def post(self, action='describe', payload=None, *, raw=None, headers=None, target='/api/flow'):
        body = json.dumps(dict(action=action, payload={} if payload is None else payload)).encode() if raw is None else raw
        return self.transport.handle_request('POST', target,
            self.headers(body) if headers is None else headers, body)

    def replace(self, headers, key, value):
        return [(name, value if name.lower() == key.lower() else item) for name, item in headers]

    def decoded(self, response):
        return json.loads(response['body'])

    def test_five_actions_dispatch_once_exact_payload_and_public_result(self):
        for action, payload in [('describe', {}), ('draft', REQUEST),
                ('register', dict(handle=HANDLE, confirm=True)),
                ('authorize', dict(handle=HANDLE, confirm=True)), ('status', dict(handle=HANDLE))]:
            response = self.post(action, payload)
            self.assertEqual(response['status'], 200)
            self.assertTrue(self.decoded(response)['ok'])
            self.assertEqual(response['mutation_possible'], action in ('draft', 'register', 'authorize'))
            self.assertEqual(self.controller.calls[-1], (action, payload))
        self.assertEqual(len(self.controller.calls), 5)

    def test_static_resources_are_exact_frozen_bytes_no_private_data_or_dispatch(self):
        self.resources['/'] = b'changed caller mapping'
        for path in RESOURCE_TYPES:
            response = self.transport.handle_request('GET', path, [('Host', '127.0.0.1:32123')], b'')
            self.assertEqual(response['status'], 200)
            self.assertEqual(response['body'], b'public fixture asset')
            self.assertIs(response['mutation_possible'], False)
            self.assertNotIn(TOKEN.encode(), response['body'])
        for path in ['/api/flow', '/bootstrap', '/provide_authorization', '/../secret',
                     '/%69ndex.html', '//index.html', ORIGIN + '/', '/?cap=' + TOKEN, '/#' + TOKEN]:
            response = self.transport.handle_request('GET', path, [('Host', '127.0.0.1:32123')], b'')
            self.assertEqual(response['status'], 404)
            self.assertNotIn(TOKEN.encode(), response['body'])
        self.assertEqual(self.controller.calls, [])

    def test_host_origin_and_cross_site_cannot_be_rebound(self):
        body = b'{"action":"describe","payload":{}}'
        headers = self.headers(body)
        for key, values in [('Host', ['localhost:32123', '127.0.0.1', '127.0.0.1:0',
                'attacker.invalid:32123', '127.0.0.1:32124', '127.0.0.1:32123.']),
                ('Origin', ['null', 'https://127.0.0.1:32123', 'http://localhost:32123',
                            ORIGIN + '/', 'https://attacker.invalid'])]:
            for value in values:
                with self.subTest(key=key, value=value):
                    self.assertEqual(self.post(raw=body, headers=self.replace(headers, key, value))['status'], 403)
        for key in ['Host', 'Origin', 'Authorization']:
            self.assertEqual(self.post(raw=body, headers=[h for h in headers if h[0] != key])['status'], 403)
        self.assertEqual(self.post(raw=body, headers=headers + [('Sec-Fetch-Site', 'cross-site')])['status'], 403)
        self.assertEqual(self.controller.calls, [])

    def test_bearer_is_required_exact_and_not_reflected(self):
        body = b'{"action":"describe","payload":{}}'
        for value in ['', TOKEN, 'bearer ' + TOKEN, 'Bearer ' + '1' * 64, 'Bearer ' + TOKEN + ' ']:
            response = self.post(raw=body, headers=self.replace(self.headers(body), 'Authorization', value))
            self.assertEqual(response['status'], 403)
            self.assertNotIn(TOKEN.encode(), response['body'])
        self.assertEqual(self.controller.calls, [])

    def test_duplicate_headers_framing_and_header_injection_refused_before_dispatch(self):
        body = b'{"action":"describe","payload":{}}'
        headers = self.headers(body)
        for name in ['host', 'origin', 'authorization', 'content-type', 'content-length']:
            self.assertEqual(self.post(raw=body, headers=headers + [(name, 'duplicate')])['status'], 400)
        for name, value in [('Transfer-Encoding', 'chunked'), ('Content-Encoding', 'gzip'),
                            ('Expect', '100-continue'), ('X-Test', 'x\r\nInjected: value'),
                            ('X-Test', '\u2603'), ('Bad Name', 'value')]:
            self.assertEqual(self.post(raw=body, headers=headers + [(name, value)])['status'], 400)
        self.assertEqual(self.post(raw=body, headers=dict(headers))['status'], 400)
        self.assertEqual(self.post(raw=body, headers=headers + [('X-Test', 'x' * 16384)])['status'], 400)
        self.assertEqual(self.controller.calls, [])

    def test_content_length_and_media_type_strict(self):
        body = b'{"action":"describe","payload":{}}'
        headers = self.headers(body)
        for value in ['', '-1', '0', '999', '+34', '034', '1, 1', '34 ']:
            self.assertEqual(self.post(raw=body, headers=self.replace(headers, 'Content-Length', value))['status'], 400)
        self.assertEqual(self.post(raw=body, headers=[h for h in headers if h[0] != 'Content-Length'])['status'], 400)
        for value in ['text/plain', 'application/x-www-form-urlencoded', 'application/json; charset=latin1']:
            self.assertEqual(self.post(raw=body, headers=self.replace(headers, 'Content-Type', value))['status'], 415)
        self.assertEqual(self.controller.calls, [])
        self.assertEqual(self.post(raw=body, headers=self.replace(headers, 'Content-Type', 'application/json; charset=utf-8'))['status'], 200)

    def test_invalid_json_utf8_duplicate_keys_and_nonfinite_numbers_rejected(self):
        bodies = [b'\xff', b'{', b'[]', b'null', b'{}', b'{"action":"describe","payload":{},"actor":"owner"}',
            b'{"action":"describe","action":"authorize","payload":{}}',
            b'{"action":"describe","payload":{"x":0,"x":1}}',
            b'{"action":"describe","payload":{"x":NaN}}',
            b'{"action":"describe","payload":{"x":Infinity}}',
            b'{"action":"describe","payload":{"x":1e9999}}',
            b'{"action":"describe","payload":{}} trailing']
        for body in bodies:
            with self.subTest(body=body): self.assertEqual(self.post(raw=body)['status'], 400)
        self.assertEqual(self.controller.calls, [])

    def test_extra_actions_payload_keys_bad_confirmations_and_shapes_refused(self):
        for action in ['provide_authorization', 'claim', 'handle', '__dict__', None, [], 1]:
            self.assertEqual(self.post(action)['status'], 400)
        for field in ['actor', 'root', 'command', 'grant', 'original_request', 'decision_ref']:
            self.assertEqual(self.post('draft', dict(REQUEST, **{field: 'private'}))['status'], 400)
            self.assertEqual(self.post('authorize', dict(handle=HANDLE, confirm=True, **{field: 'private'}))['status'], 400)
        for payload in [dict(handle=HANDLE, confirm=1), dict(handle=HANDLE, confirm=False),
                        dict(handle='bad', confirm=True), {}, [], None]:
            self.assertEqual(self.post('register', payload)['status'], 400)
        self.assertEqual(self.post('draft', dict(REQUEST, goal='\ud800'))['status'], 400)
        self.assertEqual(self.controller.calls, [])

    def test_size_limits_and_http_methods_do_not_dispatch(self):
        self.assertEqual(self.post(raw=b'x' * (MAX_BODY + 1))['status'], 413)
        for method in ['OPTIONS', 'PUT', 'DELETE', 'HEAD', 'CONNECT', 'TRACE', 'post']:
            response = self.transport.handle_request(method, '/api/flow', [('Host', '127.0.0.1:32123')], b'')
            self.assertEqual(response['status'], 405)
        self.assertEqual(self.transport.handle_request('GET', '/', [('Host', '127.0.0.1:32123')], b'x')['status'], 400)
        self.assertEqual(self.post(target='/api/flow?token=' + TOKEN)['status'], 404)
        self.assertEqual(self.controller.calls, [])

    def test_public_errors_security_headers_and_no_cors(self):
        for response in [self.post(), self.post('unknown'), self.post(raw=b'')]:
            headers = response['headers']
            self.assertEqual(headers['Cache-Control'], 'no-store')
            self.assertEqual(headers['Content-Length'], str(len(response['body'])))
            self.assertEqual(headers['Connection'], 'close')
            self.assertEqual(headers['X-Content-Type-Options'], 'nosniff')
            self.assertEqual(headers['Referrer-Policy'], 'same-origin')
            self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
            self.assertFalse(any(name.lower().startswith('access-control-') for name in headers))
            self.assertNotIn(TOKEN.encode(), response['body'])

    def test_post_call_unknown_preserves_original_effect_and_never_retries(self):
        self.controller.fail = OSError('/private/fixture/path secret approval ' + TOKEN)
        response = self.post('register', dict(handle=HANDLE, confirm=True))
        self.assertEqual(response['status'], 409)
        self.assertIs(response['mutation_possible'], True)
        self.assertEqual(self.decoded(response), dict(ok=False, error='reconciliation_required', reconciliation_required=True))
        self.assertNotIn(b'/private', response['body']); self.assertNotIn(TOKEN.encode(), response['body'])
        self.assertEqual(self.controller.view['registration']['status'], 'committed')
        self.controller.fail = None
        for action, payload in [('register', dict(handle=HANDLE, confirm=True)), ('draft', REQUEST),
                                ('authorize', dict(handle=HANDLE, confirm=True))]:
            self.assertEqual(self.post(action, payload)['status'], 409)
        self.assertEqual(len(self.controller.calls), 1)
        result = self.decoded(self.post('status', dict(handle=HANDLE)))['result']
        self.assertEqual(result['registration']['status'], 'committed')
        self.assertTrue(result['reconciliation_required']); self.assertEqual(result['writable_phase'], 'none')
        self.assertFalse(self.controller.view['reconciliation_required'])

    def test_delivery_unknown_is_sticky_and_read_projection_does_not_mutate_controller(self):
        self.assertEqual(self.post('register', dict(handle=HANDLE, confirm=True))['status'], 200)
        self.transport.mark_delivery_unknown()
        self.transport.mark_delivery_unknown()
        result = self.decoded(self.post())['result']['flow']
        self.assertTrue(result['reconciliation_required']); self.assertEqual(result['writable_phase'], 'none')
        self.assertFalse(self.controller.view['reconciliation_required'])
        before = len(self.controller.calls)
        self.assertEqual(self.post('register', dict(handle=HANDLE, confirm=True))['status'], 409)
        self.assertEqual(len(self.controller.calls), before)

    def test_private_or_unserializable_result_is_not_exposed_or_retried(self):
        for extra in [dict(root='/private/fixture'), dict(actor='owner'),
                      dict(original_inputs={'grant': 'secret'}), dict(unknown=object())]:
            with self.subTest(extra=extra):
                self.setUp(); self.controller.extra = extra
                response = self.post('register', dict(handle=HANDLE, confirm=True))
                self.assertEqual(response['status'], 409)
                self.assertNotIn(b'/private', response['body'])
                self.assertEqual(len(self.controller.calls), 1)
                self.assertEqual(self.post('register', dict(handle=HANDLE, confirm=True))['status'], 409)
                self.assertEqual(len(self.controller.calls), 1)
        for field, value in [('goal', TOKEN), ('revision', float('nan')), ('goal', {'root': '/private'})]:
            with self.subTest(field=field):
                self.setUp(); self.controller.view[field] = value
                self.assertEqual(self.post('status', dict(handle=HANDLE))['status'], 409)

    def test_invalid_pre_dispatch_request_does_not_block_later_valid_request(self):
        response = self.post('register', dict(handle=HANDLE, confirm=0))
        self.assertEqual(response['status'], 400)
        self.assertIs(response['mutation_possible'], False)
        self.assertEqual(self.controller.calls, [])
        self.assertEqual(self.post('register', dict(handle=HANDLE, confirm=True))['status'], 200)

    def test_delivery_classification_is_private_metadata_not_status_or_http_field(self):
        bad = self.post('register', dict(handle=HANDLE, confirm=True), headers=[('Host', '127.0.0.1:32123')])
        self.assertEqual(bad['status'], 403)
        self.assertIs(bad['mutation_possible'], False)
        self.controller.fail = ValueError('synthetic failure after entering action')
        failed = self.post('register', dict(handle=HANDLE, confirm=True))
        self.assertEqual(failed['status'], 409)
        self.assertIs(failed['mutation_possible'], True)
        blocked = self.post('register', dict(handle=HANDLE, confirm=True))
        self.assertEqual(blocked['status'], 409)
        self.assertIs(blocked['mutation_possible'], False)
        self.controller.fail = None
        status = self.post('status', dict(handle=HANDLE))
        self.assertEqual(status['status'], 200)
        self.assertIs(status['mutation_possible'], False)
        for response in [bad, failed, blocked, status]:
            self.assertNotIn(b'mutation_possible', response['body'])
            self.assertNotIn('mutation_possible', response['headers'])

    def test_trusted_constructor_cannot_enable_wildcard_or_private_static_route(self):
        args = dict(controller=self.controller, origin=ORIGIN, capability=TOKEN, resources=self.resources)
        for origin in ['http://0.0.0.0:32123', 'http://localhost:32123', 'http://127.0.0.1:0',
                       'http://127.0.0.1:65536', 'http://127.0.0.1:032123', ORIGIN + '/', 'https://127.0.0.1:32123']:
            with self.assertRaises(ValueError): ConsoleTransport(**dict(args, origin=origin))
        for token in ['', 'a' * 63, 'g' * 64, 'a' * 65]:
            with self.assertRaises(ValueError): ConsoleTransport(**dict(args, capability=token))
        for resources in [{'/private': b'x'}, {'/': TOKEN.encode()}, {'/': 'not bytes'}]:
            with self.assertRaises(ValueError): ConsoleTransport(**dict(args, resources=resources))


if __name__ == '__main__':
    unittest.main()
