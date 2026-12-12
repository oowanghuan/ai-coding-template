"""Prepared/not_run. Future execution needs exact isolation AND loopback admission.

This source includes one real synthetic Store/HTTP journey, not a browser test.
No fixture, socket or candidate import has been executed for this delivery.
"""
import http.client
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import test_lite_intake as fixture
from framework.lite.console_bootstrap import ConsoleBootstrap
from framework.lite import console_server as server
from framework.local.store import Store

ROOT = Path(__file__).resolve().parents[2]


class SocketFixture:
    def __init__(self, data, clock=None):
        self.data = data
        self.timeouts = []
        self.clock = clock

    def settimeout(self, value):
        self.timeouts.append(value)

    def recv(self, size):
        if self.clock is not None:
            self.clock[0] += 2
            size = min(size, 1)
        result, self.data = self.data[:size], self.data[size:]
        return result


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'not execution admission; current boundary blocked')
class ConsoleServerTests(unittest.TestCase):
    def test_fixed_assets_enable_only_served_same_origin_variant(self):
        original = (ROOT/'apps/resource-console/index.html').read_bytes()
        resources = server.console_resources(ROOT/'apps/resource-console')
        self.assertEqual(original, (ROOT/'apps/resource-console/index.html').read_bytes())
        self.assertIn(b"connect-src 'none'", original)
        self.assertNotIn(b'src="local-bridge.js"', original)
        self.assertIn(b"connect-src 'self'", resources['/'])
        self.assertIn(b'src="local-bridge.js"', resources['/'])
        self.assertEqual(resources['/'], resources['/index.html'])
        self.assertEqual(set(resources), {'/'+name for name in server.ASSETS}|{'/'})

    def test_asset_links_and_ambiguous_entry_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in server.ASSETS:
                shutil.copyfile(ROOT/'apps/resource-console'/name, root/name)
            entry = root/'index.html'; data = entry.read_bytes()
            entry.write_bytes(data+b"connect-src 'none'")
            with self.assertRaises(ValueError): server.console_resources(root)
            entry.write_bytes(data); (root/'app.js').unlink()
            (root/'app.js').symlink_to(ROOT/'apps/resource-console/app.js')
            with self.assertRaises(ValueError): server.console_resources(root)

    def test_reader_reassembles_bounded_request_and_body_without_losing_prefetch(self):
        raw = b'POST /api/flow HTTP/1.1\r\nHost: 127.0.0.1:18743\r\n\r\n{}'
        socket = SocketFixture(raw)
        with patch.object(server.time, 'monotonic', return_value=0):
            reader = server._RequestReader(socket, 5)
            self.assertEqual(reader.readline(65537), b'POST /api/flow HTTP/1.1\r\n')
            self.assertEqual(reader.readline(16385), b'Host: 127.0.0.1:18743\r\n')
            self.assertEqual(reader.readline(16385), b'\r\n')
            self.assertEqual(reader.read(2), b'{}')
            reader.close()
            with self.assertRaises(TimeoutError): reader.read(1)

    def test_read_deadline_is_total_despite_slow_successful_recv_calls(self):
        clock = [0]
        socket = SocketFixture(b'GET / HTTP/1.1\r\n', clock)
        with patch.object(server.time, 'monotonic', side_effect=lambda: clock[0]):
            reader = server._RequestReader(socket, 5)
            with self.assertRaises(TimeoutError): reader.readline(65537)
        self.assertEqual(socket.timeouts, [5, 3, 1])
        self.assertLess(len(socket.timeouts), len(b'GET / HTTP/1.1\r\n'))

    def handler(self, line=b'POST /api/flow HTTP/1.1\r\n', headers=b''):
        handler = object.__new__(server._Handler)
        handler.raw_requestline = line
        handler.rfile = io.BytesIO(headers)
        handler._fixed_error = Mock()
        handler.client_address = ('127.0.0.1', 1234)
        handler.server = Mock()
        return handler

    def test_parser_rejects_ambiguous_framing_and_duplicates_before_body(self):
        for headers in [b'Content-Length: 2\r\ncontent-length: 2\r\n',
                        b'Transfer-Encoding: chunked\r\n', b'Content-Encoding: gzip\r\n', b'Expect: 100-continue\r\n',
                        b'Upgrade: websocket\r\n', b'Host: x\r\n Host: y\r\n']:
            handler = self.handler(headers=headers+b'\r\nUNREAD-BODY')
            self.assertFalse(handler.parse_request())
            handler._fixed_error.assert_called_once()
            handler.server.transport.handle_request.assert_not_called()

    def test_parser_caps_line_header_count_and_total_header_bytes(self):
        cases = [(b'GET /'+b'x'*2048+b' HTTP/1.1\r\n', b'\r\n'),
                 (b'GET / HTTP/1.1\r\n', b''.join(('X-%d: a\r\n'%i).encode() for i in range(65))+b'\r\n'),
                 (b'GET / HTTP/1.1\r\n', b'X: '+b'x'*server.HEADER_LIMIT+b'\r\n\r\n')]
        for line, headers in cases:
            handler = self.handler(line, headers)
            self.assertFalse(handler.parse_request())
            self.assertLessEqual(handler.rfile.tell(), server.HEADER_LIMIT+1)

    def test_payload_read_rejects_short_large_and_unsupported_framing(self):
        from email.message import Message
        for length, content in [('131073', b''), ('4', b'{}'), ('-1', b'')]:
            handler = self.handler(headers=content); handler.command='POST'; handler.path='/api/flow'
            handler.headers=Message(); handler.headers['Content-Length']=length
            handler._dispatch()
            handler._fixed_error.assert_called_once()
            handler.server.transport.handle_request.assert_not_called()

    def test_lost_response_marks_only_possible_controller_mutations(self):
        from email.message import Message
        for method, possible in [('GET', False), ('POST', False), ('POST', True)]:
            handler=self.handler(); handler.command=method; handler.path='/' if method=='GET' else '/api/flow'
            handler.headers=Message()
            if method=='POST': handler.headers['Content-Length']='0'
            handler.server.transport.handle_request.return_value={'status':200,'headers':{},'body':b'{}','mutation_possible':possible}
            handler.send_response=Mock();handler.send_header=Mock();handler.end_headers=Mock()
            handler.wfile=Mock();handler.wfile.write.side_effect=BrokenPipeError()
            handler._dispatch()
            self.assertEqual(handler.server.transport.handle_request.call_count,1)
            self.assertEqual(handler.server.transport.mark_delivery_unknown.call_count,1 if possible else 0)
            self.assertTrue(handler.close_connection)

    def test_fixed_server_factory_never_binds_browser_selected_or_privileged_addresses(self):
        for origin in ['http://0.0.0.0:18743','http://localhost:18743','http://127.0.0.1:0','http://127.0.0.1:80','http://127.0.0.1:018743']:
            with patch.object(server,'_LoopbackServer') as factory:
                with self.assertRaises(ValueError):
                    with server.open_console_server(controller=Mock(),origin=origin,capability='a'*64,resources={'/':b'page'}):pass
                factory.assert_not_called()
        with patch.object(server,'_LoopbackServer') as factory:
            with server.open_console_server(controller=Mock(),origin='http://127.0.0.1:18743',capability='a'*64,resources={'/':b'page'}) as instance:
                factory.assert_called_once_with(('127.0.0.1',18743),server._Handler,bind_and_activate=False)
                instance.server_bind.assert_called_once();instance.server_activate.assert_called_once()
            instance.server_close.assert_called_once()

    def test_prepared_actual_http_draft_register_and_restore_journey(self):
        # Requires future isolated loopback admission, not just the class flag.
        fixture.LiteIntakeTests.setUp(self)
        project=Store(self.root).inspect()['state']['snapshot']['project']['id']
        artifacts=self.root.parent/'http-original-inputs';artifacts.mkdir(mode=0o700)
        args=dict(root=self.root,project_id=project,actor='fixture-owner',allowed_paths=['docs/welcome.md'],
                  bootstrap_id='fixed-http-fixture',artifact_root=artifacts)
        capability=secrets.token_hex(32);origin='http://127.0.0.1:18743'
        def request(method,path,payload=None,authenticated=True):
            connection=http.client.HTTPConnection('127.0.0.1',18743,timeout=3)
            try:
                body=json.dumps(payload).encode() if payload is not None else None
                headers={'Origin':origin,'Content-Type':'application/json'}
                if authenticated:headers['Authorization']='Bearer '+capability
                connection.request(method,path,body=body,headers=headers)
                response=connection.getresponse();return response.status,response.read()
            finally:connection.close()
        with ConsoleBootstrap(**args,fresh=True) as controller:
            with server.open_console_server(controller=controller,origin=origin,capability=capability,
                    resources=server.console_resources(ROOT/'apps/resource-console')) as httpd:
                thread=threading.Thread(target=httpd.serve_forever,kwargs={'poll_interval':0.02});thread.start()
                try:
                    code,page=request('GET','/');self.assertEqual(code,200);self.assertNotIn(capability.encode(),page)
                    before=self.state_path.read_bytes()
                    code,_=request('POST','/api/flow',{'action':'draft','payload':fixture.REQUEST},False)
                    self.assertEqual(code,403);self.assertEqual(before,self.state_path.read_bytes())
                    code,raw=request('POST','/api/flow',{'action':'draft','payload':fixture.REQUEST});self.assertEqual(code,200)
                    draft=json.loads(raw)['result'];self.assertEqual(before,self.state_path.read_bytes())
                    code,raw=request('POST','/api/flow',{'action':'register','payload':{'handle':draft['handle'],'confirm':True}})
                    self.assertEqual(code,200);registered=json.loads(raw)['result']
                    self.assertEqual(registered['registration']['status'],'committed')
                    self.assertEqual(registered['execution_admission'],'not_checked')
                    original=controller.original_provenance()
                finally:
                    httpd.shutdown();thread.join(timeout=3);self.assertFalse(thread.is_alive())
        authority=self.state_path.read_bytes()
        with ConsoleBootstrap(**args) as restored:
            self.assertEqual(restored.original_provenance(),original)
            self.assertEqual(restored.handle('status',{'handle':draft['handle']}),registered)
            self.assertEqual(authority,self.state_path.read_bytes())
