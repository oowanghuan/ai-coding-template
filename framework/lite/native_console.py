"""Serve the original installed native project through the existing console.

This composition creates no project, worker, grant or model session. The trusted
launcher supplies an independently admitted serving boundary, the original setup
bytes and the exact assets. No remote deployment or runtime admission occurs on
import. Opening with no launcher leaves native execution disabled.
"""
from contextlib import contextmanager
import secrets
import math
import time

from framework.lite.console_fixture_launcher import FixtureConsoleSession, _boundary_lifetime
from framework.lite.console_server import console_resources, open_console_server
from framework.lite.native_install import open_native_app


class NativeConsoleSession:
    """Native facade over the existing finite HTTP lifetime implementation.

Only the shared HTTP/capability/poll lifecycle is reused; no synthetic project,
fixture dispatcher, generated approval or fixture execution API is exposed.
Stopping accepts does not prove that any Worker has stopped.
"""
    def __init__(self, session):
        self.__session = session
        self.__checker_enabled = False

    def take_url(self):
        return self.__session.take_url()

    def describe(self):
        return self.__session.describe()

    def original_provenance(self):
        return self.__session.original_provenance()

    def provide_authorization(self, *, handle, original_request):
        return self.__session.provide_authorization(handle=handle, original_request=original_request)

    def configure_capture(self, *, bridge):
        """Trusted in-process ingress only, sharing the active HTTP lifetime."""
        self.__session._alive()
        with self.__session._mutex:
            self.__session._alive()
            return self.__session._controller.configure_capture(bridge=bridge)

    def capture_inputs(self, *, handle, confirm):
        """Explicit original capture; no checker/launch/submit is inferred."""
        self.__session._alive()
        with self.__session._mutex:
            self.__session._alive()
            return self.__session._controller.capture_inputs(handle=handle,confirm=confirm)

    def configure_completion(self, *, reader, recovery, expected_result_sha256,
                             recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        """Bind the original protected dependencies, never browser configuration.

        This facade does not instantiate observers, derive approval pins or
        claim that the serving boundary also admits native execution/checkers.
        """
        self.__session._alive()
        with self.__session._mutex:
            self.__session._alive()
            return self.__session._controller.configure_completion(reader=reader,recovery=recovery,
                expected_result_sha256=expected_result_sha256,recovery_review_sha256=recovery_review_sha256,
                worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds)

    def serve_once(self, *, timeout_seconds=0.25):
        result=self.__session.serve_once(timeout_seconds=timeout_seconds)
        if result and self.__checker_enabled:
            with self.__session._mutex:
                self.__session._alive()
                self.__session._controller.tick_checker()
        return result

    def configure_check_driver(self, **dependencies):
        """Trusted startup only; no free paths or dependency objects over HTTP."""
        self.__session._alive()
        with self.__session._mutex:
            self.__session._alive()
            self.__session._controller.configure_check_driver(**dependencies)
            self.__checker_enabled=True

    def configure_completion_observer(self, *, reader, observer, expected_result_sha256,
                                      recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        """Trusted-only assembly under the same HTTP/controller lifetime lock."""
        self.__session._alive()
        with self.__session._mutex:
            self.__session._alive()
            return self.__session._controller.configure_completion_observer(reader=reader,observer=observer,
                expected_result_sha256=expected_result_sha256,recovery_review_sha256=recovery_review_sha256,
                worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds)

    def serve(self, *, max_requests=64, deadline_seconds=60):
        if not self.__checker_enabled:
            return self.__session.serve(max_requests=max_requests, deadline_seconds=deadline_seconds)
        if (type(max_requests) is not int or not 1<=max_requests<=4096 or type(deadline_seconds) not in (int,float)
                or not math.isfinite(deadline_seconds) or not 0<deadline_seconds<=3600):
            raise ValueError('bounded original service lifetime required')
        self.__session._alive();end=time.monotonic()+deadline_seconds;polls=0
        while polls<max_requests and time.monotonic()<end:
            if not self.serve_once(timeout_seconds=min(.25,end-time.monotonic())):break
            polls+=1
        return dict(polls=polls,stop_requested=self.__session._stop.is_set(),deadline_reached=time.monotonic()>=end)

    def request_stop(self):
        return self.__session.request_stop()


@contextmanager
def open_native_console(*, original_setup_bytes, expected_sha256, asset_root,
                        serving_boundary, port=18743, launcher=None, worker=None, checker_dependencies=None):
    """Hold boundary -> original app lock -> listener, unwinding in reverse.

No fresh/recovery switch is accepted here: native_install reads the original
installation/open intent and chooses the existing Bootstrap restoration path.
Neither this context object nor a successful listener bind admits candidate
execution. The exact app, source, assets and execution boundary require review.
The returned capability URL is secret, delivered once and never persisted.
"""
    if (serving_boundary is None
            or not callable(getattr(serving_boundary, '__enter__', None))
            or not callable(getattr(serving_boundary, '__exit__', None))):
        raise ValueError('explicit independently admitted serving boundary required')
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError('explicit unprivileged loopback port required')
    if (launcher is None) != (worker is None):
        raise ValueError('original launcher and worker must be supplied together')
    with _boundary_lifetime(serving_boundary):
        resources = console_resources(asset_root)
        with open_native_app(original_setup_bytes=original_setup_bytes,
                expected_sha256=expected_sha256, launcher=launcher, worker=worker) as app:
            origin = 'http://127.0.0.1:' + str(port)
            capability = secrets.token_hex(32)
            with open_console_server(controller=app, origin=origin,
                    capability=capability, resources=resources) as server:
                lifecycle = FixtureConsoleSession(controller=app, server=server, origin=origin,
                    capability=capability, fixture=None, invoke=None)
                try:
                    session=NativeConsoleSession(lifecycle)
                    if checker_dependencies is not None:session.configure_check_driver(**checker_dependencies)
                    yield session
                finally:
                    lifecycle._finish()
