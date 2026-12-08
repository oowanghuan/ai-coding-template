"""Fixed loopback HTTP wiring for an independently admitted synthetic controller.

SOURCE ONLY on the current M5. Importing this module is not runtime admission.
No command-line launcher, credentials, provider, automatic browser opening or
project selection is supplied. A trusted launcher must first admit exact code,
hold ConsoleBootstrap for the server's entire lifetime and create a new random
secrets.token_hex(32) capability. Deliver it locally as /#v4-cap=<capability>,
never a query parameter, log message or public bootstrap response.
"""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import re
import stat
import time

from framework.lite.console_transport import ConsoleTransport
from framework.local.storage import root_path, safe_path

BODY_LIMIT = 128 * 1024
HEADER_LIMIT = 16 * 1024
ASSETS = ('index.html', 'model.js', 'demo.js', 'app.js', 'task-flow.js',
          'local-bridge.js', 'styles.css', 'management.html', 'management.css',
          'management.js', 'management-model.js', 'management-snapshot.js',
          'management-proposal.js', 'management-current-snapshot.js',
          'management-reconcile.js', 'management-receipt.js', 'management-receipt-data.js')


def console_resources(directory):
    """Read a fixed, reviewed asset set; directory is NEVER a browser input.

    The caller must protect these exact assets against candidate/other writers.
    This method detects links and unexpected entry markup, not malicious edits
    by a host identity with equivalent access. It does not attest source hashes.
    """
    root = root_path(directory)
    resources = {}
    for name in ASSETS:
        path = safe_path(root, name)
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 2 * 1024 * 1024:
            raise ValueError('invalid fixed console asset')
        data = path.read_bytes()
        if len(data) > 2 * 1024 * 1024:
            raise ValueError('fixed console asset too large')
        resources['/' + name] = data
    entry = resources['/index.html']
    policy = b"connect-src 'none'"
    anchor = b'  <script defer src="task-flow.js"></script>'
    if entry.count(policy) != 1 or entry.count(anchor) != 1 or b'src="local-bridge.js"' in entry:
        raise ValueError('unexpected fixed console entry')
    # Static file preview keeps connect-src none. Only this reviewed serving path
    # enables its own same-origin API and the fragment-capability client.
    entry = entry.replace(policy, b"connect-src 'self'").replace(
        anchor, anchor + b'\n  <script defer src="local-bridge.js"></script>')
    resources['/'] = resources['/index.html'] = entry
    return resources


class _LoopbackServer(HTTPServer):
    # Reuse a fully closed fixed loopback listener after TCP TIME_WAIT.
    # Never share a live listener: SO_REUSEPORT remains explicitly disabled.
    allow_reuse_address = True
    allow_reuse_port = False

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(5)
        return connection, address

    def handle_error(self, request, client_address):
        # Parser/read errors are not evidence of controller writes. Dispatch and
        # response uncertainty are classified inside _Handler instead.
        pass


class _RequestReader:
    """Bound every recv by the remaining TOTAL request-read deadline."""
    def __init__(self, connection, deadline):
        self.connection = connection
        self.deadline = deadline
        self.buffer = bytearray()
        self.closed = False
        self.first_line = True

    def _remaining(self):
        remaining = self.deadline - time.monotonic()
        if self.closed or remaining <= 0:
            raise TimeoutError('request read unavailable')
        return remaining

    def _receive(self, maximum):
        self.connection.settimeout(self._remaining())
        data = self.connection.recv(min(maximum, 4096))
        self.buffer.extend(data)
        return bool(data)

    def readline(self, limit=2049):
        self._remaining()
        # Request line is capped here too; HTTP header parsing is separately
        # replayed from a bounded BytesIO only after complete preflight.
        limit = min(limit, 2049 if self.first_line else HEADER_LIMIT + 1)
        self.first_line = False
        while True:
            newline = self.buffer.find(b'\n', 0, limit)
            if newline >= 0:
                size = newline + 1
                break
            if len(self.buffer) >= limit:
                size = limit
                break
            if not self._receive(limit - len(self.buffer)):
                size = len(self.buffer)
                break
        self._remaining()
        result = bytes(self.buffer[:size]); del self.buffer[:size]
        return result

    def read(self, size):
        self._remaining()
        if type(size) is not int or not 0 <= size <= BODY_LIMIT:
            raise ValueError('bounded body read required')
        while len(self.buffer) < size and self._receive(size - len(self.buffer)):
            pass
        self._remaining()
        result = bytes(self.buffer[:size]); del self.buffer[:size]
        return result

    def close(self):
        self.closed = True
        self.buffer.clear()


class _Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'  # one bounded request, then close
    server_version = 'V4Console'
    sys_version = ''

    def setup(self):
        super().setup()
        self.rfile.close()
        self.rfile = _RequestReader(self.connection, time.monotonic() + 5)

    def parse_request(self):
        self.command = None
        self.request_version = 'HTTP/1.0'
        self.requestline = ''
        if len(self.raw_requestline) > 2048 or not re.fullmatch(
                rb'(?:GET|POST) [\x21-\x7e]+ HTTP/1\.[01]\r\n', self.raw_requestline):
            self._fixed_error(400)
            return False
        lines = []; total = 0; names = set()
        try:
            while True:
                # One extra byte is only an overflow sentinel, not another line
                # allowance after earlier headers consumed the total budget.
                line = self.rfile.readline(HEADER_LIMIT - total + 1)
                total += len(line)
                if total > HEADER_LIMIT or not line.endswith(b'\r\n'):
                    self._fixed_error(431)
                    return False
                lines.append(line)
                if line == b'\r\n':
                    break
                name, separator, value = line[:-2].partition(b':')
                if (len(lines) > 64 or not separator or
                        not re.fullmatch(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name) or
                        any(byte < 32 or byte > 126 for byte in value) or
                        name.lower() in names or name.lower() in (b'transfer-encoding', b'content-encoding', b'expect', b'upgrade')):
                    self._fixed_error(400)
                    return False
                names.add(name.lower())
        except OSError:
            self._fixed_error(408)
            return False
        stream = self.rfile
        self.rfile = io.BytesIO(b''.join(lines))
        try:
            return super().parse_request()
        finally:
            self.rfile = stream

    def log_message(self, format, *args):
        pass  # No URL/header/error logging; capability must never reach logs.

    def send_error(self, code, message=None, explain=None):
        # Base parser and unknown-method errors must not reflect request data.
        self._fixed_error(code if code in (400, 408, 411, 413, 414, 431, 501, 505) else 400)

    def handle_expect_100(self):
        self._fixed_error(400)
        return False

    def _fixed_error(self, status):
        self.close_connection = True
        payload = b'{"ok":false,"error":"request_rejected"}'
        try:
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(payload)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Connection', 'close')
            self.end_headers()
            self.wfile.write(payload)
            self.wfile.flush()
        except OSError:
            # No controller call happened on this fixed parser-error path.
            pass

    def _dispatch(self):
        self.close_connection = True
        headers = list(self.headers.raw_items())
        lower = [(name.lower(), value) for name, value in headers]
        lengths = [value for name, value in lower if name == 'content-length']
        if any(name in ('transfer-encoding', 'content-encoding', 'expect', 'upgrade') for name, _ in lower) or len(lengths) > 1:
            self._fixed_error(400)
            return
        if self.command == 'POST' and len(lengths) != 1:
            self._fixed_error(411)
            return
        if lengths and not re.fullmatch(r'[0-9]{1,9}', lengths[0]):
            self._fixed_error(400)
            return
        size = int(lengths[0]) if lengths else 0
        if size > BODY_LIMIT:
            self._fixed_error(413)
            return
        if self.command == 'GET' and size:
            self._fixed_error(400)
            return
        try:
            body = self.rfile.read(size) if size else b''
        except OSError:
            self._fixed_error(408)
            return
        if len(body) != size:
            self._fixed_error(400)
            return
        result = None
        try:
            result = self.server.transport.handle_request(self.command, self.path, headers, body)
            self.send_response(result['status'])
            for name, value in result['headers'].items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(result['body'])
            self.wfile.flush()
        except Exception:
            # Once dispatched a lost response is not proof that no write occurred.
            # Retain the transport's sticky restriction; never dispatch again.
            if ((result is None and self.command == 'POST') or
                    (result is not None and result['mutation_possible'])):
                self.server.transport.mark_delivery_unknown()
            self.close_connection = True

    def do_GET(self):
        self._dispatch()

    def do_POST(self):
        self._dispatch()


@contextmanager
def open_console_server(*, controller, origin, capability, resources):
    """Bind ONLY when a separately reviewed launcher explicitly calls this API.

    Single-threaded requests complement the bootstrap's process-lifetime lock;
    neither excludes unrelated writers bypassing that bootstrap. The caller must
    hold the bootstrap context, supply reviewed resource bytes and stop the
    server before releasing it. This function never creates/resumes a model.
    """
    if not isinstance(origin, str) or not re.fullmatch(r'http://127\.0\.0\.1:[0-9]{1,5}', origin):
        raise ValueError('fixed loopback origin required')
    port = int(origin.rsplit(':', 1)[1])
    if not 1024 <= port <= 65535 or origin != 'http://127.0.0.1:' + str(port):
        raise ValueError('explicit unprivileged loopback port required')
    transport = ConsoleTransport(controller=controller, origin=origin,
                                 capability=capability, resources=resources)
    server = _LoopbackServer(('127.0.0.1', port), _Handler, bind_and_activate=False)
    server.transport = transport
    try:
        server.server_bind()
        server.server_activate()
        yield server
    finally:
        server.server_close()
