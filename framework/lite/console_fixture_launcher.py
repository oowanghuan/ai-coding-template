"""Explicit product composition for an already admitted synthetic fixture domain.

SOURCE ONLY on the current M5: neither this module nor the old runner sandbox
policy establishes execution admission. The trusted harness must independently
admit the complete candidate code/assets/domain BEFORE importing or calling it.
``serving_boundary`` is that caller's actual lifetime dependency, not a boolean,
hash or context-object proof of isolation. There is no default boundary, fallback
dispatcher, environment-flag override, CLI, browser opener or background thread.

This entry reads an EXISTING installed fixture and fixed assets, holds the
existing ConsoleBootstrap lock, and actually opens the existing loopback server.
It never initializes Store, registers a provider/worker/session, manufactures an
Owner decision or accepts a delivery. A fresh browser capability is returned once
to the trusted caller as a fragment URL; it is never logged, printed or persisted.

Trusted journey: browser draft/register -> caller reads original_provenance and
obtains the original bounded Owner decision -> provide_authorization -> browser
authorize -> enable_fixture_execution -> browser execute-fixture/quality-status.
No approval, configuration, claim or execution is automatic on open or recovery.
Recovered original requests/unknowns remain under the existing bootstrap rules.
"""
from contextlib import contextmanager
import copy
import math
import os
import secrets
import sys
import threading
import time

from framework.lite.console_bootstrap import ConsoleBootstrap
from framework.lite.console_execution import ConsoleExecution
from framework.lite.console_server import console_resources, open_console_server
from framework.local.storage import root_path
from framework.local.store import Store, find


def _check_fixture_identity(root, project_id, actor, allowed_paths, fixture):
    """Read current fixture metadata, never initialize or repair it."""
    observed = Store(root).inspect()
    state = observed['state']; snapshot = state['snapshot']; project = snapshot['project']
    if (observed['consistency_errors'] or project['id'] != project_id or project['profile'] != 'lite'
            or actor not in project['owner_principals']):
        raise ValueError('existing consistent trusted Lite fixture required')
    if fixture is None:
        return
    worker = find(snapshot['workers'], fixture['worker_id'])
    session = find(snapshot['sessions'], fixture['session_id'])
    if (worker['principal'] != fixture['actor'] or session['worker_ref'] != worker['id']
            or session['provider_ref'] != worker['provider_ref'] or session['host_ref'] != worker['host_ref']
            or 'spec' not in worker['capabilities'] or 'role-owner' not in worker['role_refs']
            or list(allowed_paths) != [fixture['path']]):
        raise ValueError('existing fixed synthetic worker/session/document binding differs')
    # Presence only: provider metadata is not a login, provider call or live CLI.
    find(snapshot['providers'], worker['provider_ref'])
    find(snapshot['hosts'], worker['host_ref'])


def _duration(value, maximum):
    if (type(value) not in (int, float) or not math.isfinite(value)
            or not 0 < value <= maximum):
        raise ValueError('bounded positive request-loop duration required')
    return float(value)


@contextmanager
def _boundary_lifetime(boundary):
    """Unwind the trusted dependency without allowing it to hide body failures."""
    boundary.__enter__()
    try:
        yield
    except BaseException:
        boundary.__exit__(*sys.exc_info())  # A truthy return must not suppress unknown outcomes.
        raise
    else:
        boundary.__exit__(None, None, None)


class FixtureConsoleSession:
    """Trusted in-process handle; never expose this object through browser RPC.

    Serve calls are synchronous and serialized with trusted configuration and
    cleanup. Their deadlines bound NEW request polling only; they cannot preempt
    an active controller invocation. The independently admitted invocation must
    own its timeout/process-stop boundary. Closing the HTTP/controller handles
    does not prove that all native/external writers stopped, clear an unknown
    operation, or remove any workspace/evidence. No raw controller/server API is
    intentionally exported; the browser uses only the existing HTTP contract.
    """
    def __init__(self, *, controller, server, origin, capability, fixture, invoke):
        self._controller = controller
        self._server = server
        self._url = origin + '/#v4-cap=' + capability
        self._fixture = copy.deepcopy(fixture)
        self._invoke = invoke
        self._pid = os.getpid()
        self._mutex = threading.RLock()
        self._stop = threading.Event()
        self._closed = False

    def _alive(self):
        # Before acquiring an inherited Python lock, which may have been owned
        # by a different thread at fork. A child cannot use inherited capability.
        if os.getpid() != self._pid or self._closed:
            raise ValueError('fixture console closed or inherited across fork')

    def take_url(self):
        """Return the local capability fragment ONCE, to the trusted caller only."""
        self._alive()
        with self._mutex:
            self._alive()
            if self._url is None:
                raise ValueError('local entry capability already consumed')
            value = self._url
            self._url = None
            return value

    def describe(self):
        self._alive()
        with self._mutex:
            self._alive()
            return self._controller.handle('describe', {})

    def original_provenance(self):
        self._alive()
        with self._mutex:
            self._alive()
            return self._controller.original_provenance()

    def provide_authorization(self, *, handle, original_request):
        """Forward the ORIGINAL trusted grant; never synthesize/renew a decision."""
        self._alive()
        with self._mutex:
            self._alive()
            return self._controller.provide_authorization(handle=handle,
                                                           original_request=copy.deepcopy(original_request))

    def enable_fixture_execution(self, *, handle):
        """Bind only the constructor's fixed fixture after original authorization.

        This method never executes work and cannot clear sticky unknowns. The
        supplied invocation is an actual trusted dependency, NOT an admission
        attestation. After restart it must be explicitly supplied and bound again.
        It must target execute_fixture_operation (the original Darwin runner) or
        execute_linux_fixture_operation (the fixed Linux synthetic runner) through
        the accurately reviewed isolated adapter. If the entire app is already
        in that admitted domain, the caller may explicitly supply the selected
        fixed function itself. Neither callable establishes admission. This module
        never imports it as a default callback or falls back to host execution.
        """
        self._alive()
        with self._mutex:
            self._alive()
            if self._fixture is None or self._invoke is None:
                raise ValueError('fixed fixture invocation is not configured')
            original = self._controller.original_provenance()['inputs']
            registration = original['registration']
            if (original['handle'] != handle or registration is None
                    or registration['payload']['request']['allowed_paths'] != [self._fixture['path']]
                    or registration['payload']['work_package']['allowed_paths'] != [self._fixture['path']]):
                raise ValueError('original registered document differs from the fixed fixture')
            return self._controller.configure_fixture_execution(**copy.deepcopy(self._fixture), invoke=self._invoke)

    def capture_delivery(self, *, handle):
        """Trusted-only existing capture for independent quality tooling."""
        self._alive()
        with self._mutex:
            self._alive()
            return self._controller.captured_fixture_delivery(handle=handle)

    def provide_quality_observation(self, *, handle, authority_sha256,
                                    original_delivery_requests=None, artifacts=None, expected_hashes=None):
        """Forward original protected quality bytes/pins, never create acceptance.

        The independent trusted collector/Gate caller supplies these observations.
        This method does not run them, derive an oracle from output, mint pins,
        sign results or write Store acceptance. It is not a browser route.
        """
        self._alive()
        with self._mutex:
            self._alive()
            return self._controller.provide_quality_observation(handle=handle,
                authority_sha256=authority_sha256,
                original_delivery_requests=copy.deepcopy(original_delivery_requests),
                artifacts=copy.deepcopy(artifacts), expected_hashes=copy.deepcopy(expected_hashes))

    def serve_once(self, *, timeout_seconds=0.25):
        """One bounded idle accept poll; True is NOT proof a request succeeded."""
        timeout = _duration(timeout_seconds, 1)
        self._alive()
        with self._mutex:
            self._alive()
            if self._stop.is_set():
                return False
            self._server.timeout = timeout
            self._server.handle_request()
            return True

    def serve(self, *, max_requests=64, deadline_seconds=60):
        """Synchronous finite accept polls; no serve_forever/thread/shutdown pair.

        max_requests is an upper bound on polling attempts, including empty
        timeouts; it is not a success count. The deadline never cancels a running
        invocation or grants permission to retry it. The caller must leave the
        outer context to close the listener and release the controller lock.
        """
        if type(max_requests) is not int or not 1 <= max_requests <= 4096:
            raise ValueError('bounded request poll count required')
        duration = _duration(deadline_seconds, 3600)
        self._alive()
        deadline = time.monotonic() + duration
        polls = 0
        while polls < max_requests and not self._stop.is_set():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            if not self.serve_once(timeout_seconds=min(0.25, remaining)):
                break
            polls += 1
        return dict(polls=polls, stop_requested=self._stop.is_set(), deadline_reached=time.monotonic() >= deadline)

    def request_stop(self):
        """Stop subsequent accepts. Does NOT interrupt or certify stopped workers."""
        self._alive()
        self._stop.set()

    def _finish(self):
        # Called before the server context exits, so no current request/config
        # method can overlap server_close or the bootstrap's lock release.
        if os.getpid() != self._pid:
            self._closed = True
            self._url = None
            return  # Outer contexts drop child FD references, never LOCK_UN parent.
        self._stop.set()
        with self._mutex:
            self._closed = True
            self._url = None
            self._invoke = None


@contextmanager
def open_fixture_console(*, root, project_id, actor, allowed_paths, bootstrap_id,
                         artifact_root, asset_root, port=18743, fresh=False,
                         serving_boundary=None, fixture=None, invoke=None):
    """Open the actual existing server under the original controller lifecycle.

    root/identity/paths/port/fixture are trusted deployment inputs, never browser
    input. serving_boundary is an ALREADY REVIEWED harness context object; its
    existence or successful __enter__ does not prove actual isolation. Missing
    dependency fails before resources, Store, provenance or sockets are touched.
    Do not supply nullcontext or a fake context as a real admission workaround.

    The caller explicitly chooses fresh vs recovery; there is no fallback from
    recovery failure to a new bootstrap or operation ID. Failure at any stage
    unwinds already entered contexts without erasing evidence or retrying. Use
    this context for the entire service lifetime; no thread is started here.
    """
    if (serving_boundary is None
            or not callable(getattr(serving_boundary, '__enter__', None))
            or not callable(getattr(serving_boundary, '__exit__', None))):
        raise ValueError('explicit independently admitted serving boundary dependency required')
    if type(port) is not int or not 1024 <= port <= 65535 or type(fresh) is not bool:
        raise ValueError('fixed unprivileged port and explicit recovery mode required')
    if invoke is not None and not callable(invoke):
        raise ValueError('actual trusted invocation dependency required')
    fixed = copy.deepcopy(fixture)
    paths = copy.deepcopy(allowed_paths)
    if fixed is None:
        if invoke is not None:
            raise ValueError('invocation requires a fixed synthetic fixture')
    else:
        fields = {'worker_id', 'session_id', 'actor', 'path', 'content', 'lease_seconds', 'timeout'}
        if type(fixed) is not dict or set(fixed) != fields:
            raise ValueError('exact fixed synthetic fixture fields required')
        ConsoleExecution._fixture_shape(fixed)
        if paths != [fixed['path']]:
            raise ValueError('launcher serves exactly the fixed fixture document scope')
    with _boundary_lifetime(serving_boundary):
        project_root = root_path(root)
        resources = console_resources(asset_root)
        _check_fixture_identity(project_root, project_id, actor, paths, fixed)
        with ConsoleBootstrap(root=project_root, project_id=project_id, actor=actor,
                allowed_paths=paths, bootstrap_id=bootstrap_id, artifact_root=artifact_root, fresh=fresh) as controller:
            capability = secrets.token_hex(32)
            origin = 'http://127.0.0.1:' + str(port)
            with open_console_server(controller=controller, origin=origin,
                    capability=capability, resources=resources) as server:
                session = FixtureConsoleSession(controller=controller, server=server, origin=origin,
                                                capability=capability, fixture=fixed, invoke=invoke)
                try:
                    yield session
                finally:
                    session._finish()
