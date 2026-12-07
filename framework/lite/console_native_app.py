"""Fixed native-task caller for an existing installed Lite Store.

SOURCE composition only. A trusted deployment may connect ``handle`` to the
existing ConsoleServer; construction never starts a listener/provider. It must
supply the reviewed actual Ubuntu launcher, original finite Owner request and
existing registered worker. No test fixture, new Store, grant generator or SSH
fallback is used. Completion stays disabled until original protected checker
outputs and an independently admitted recovery observer are explicitly bound.
"""
import copy
from framework.lite.console_bootstrap import ConsoleBootstrap
from framework.lite.native_task import PROFILE, PATHS


class NativeConsoleApp:
    def __init__(self, *, root, project_id, actor, bootstrap_id, artifact_root,
                 fresh=False, launcher=None, worker=None):
        if (launcher is None) != (worker is None):
            raise ValueError('launcher and existing worker binding must be supplied together')
        if worker is not None and (type(worker) is not dict or set(worker) != {'worker_id','session_id','actor'}):
            raise ValueError('fixed trusted worker identity required')
        self._launcher = launcher
        self._worker = copy.deepcopy(worker)
        self._checker_dependencies = None
        self._controller = ConsoleBootstrap(root=root, project_id=project_id, actor=actor,
            allowed_paths=list(PATHS), bootstrap_id=bootstrap_id, artifact_root=artifact_root,
            fresh=fresh, task_profile=PROFILE)
        try:
            original = self._controller.original_provenance()
            if launcher is not None and original.get('execution') is not None:
                # Restore only the already persisted binding. No new config or
                # launch is created while opening an existing controller.
                self.bind_existing_worker(handle=original['inputs']['handle'])
        except BaseException:
            self._controller.close()
            raise

    def handle(self, action, payload):
        """Public route only. No actor/argv/pins/authorization ingress here."""
        result = self._controller.handle(action, payload)
        if action == 'authorize' and self._launcher is not None:
            # Only a committed explicit authorization can configure this fixed
            # dependency. A failed/lost bind preserves the committed approval;
            # no execute/renew/retry is performed here.
            self.bind_existing_worker(handle=result['handle'])
        return result

    def provide_authorization(self, *, handle, original_request):
        """Trusted ingress; never generates, renews or commits a grant."""
        return self._controller.provide_authorization(handle=handle, original_request=original_request)

    def bind_existing_worker(self, *, handle):
        """Trusted lifecycle step after explicit browser authorization.

        On restore supply the same original launcher/worker; this only binds it,
        never calls execute-native or replays any original invocation. Missing
        dependencies stay disabled; a callable alone is not a launcher.
        """
        if self._launcher is None:
            raise ValueError('native launcher is not installed or admitted')
        state = self.handle('status', {'handle': handle})
        if state['authorization']['receipt_status'] != 'committed':
            raise ValueError('original finite authorization must be committed first')
        result=self._controller.configure_native_execution(**self._worker, launcher=self._launcher)
        self._bind_checker()
        return result

    def configure_check_driver(self, *, bridge, caller, recovery_factory):
        """Trusted startup dependencies; no launch or capture while configuring."""
        from framework.lite.native_capture import NativeCaptureBridge
        from framework.lite.native_check_driver import ProtectedCheckerCaller
        from framework.adapters.native_service_recovery import NativeServiceRecoveryFactory
        if (type(bridge) is not NativeCaptureBridge or type(caller) is not ProtectedCheckerCaller
                or type(recovery_factory) is not NativeServiceRecoveryFactory or self._worker is None):
            raise ValueError('fixed original checker dependencies required')
        current=getattr(self,'_checker_dependencies',None)
        value=dict(bridge=bridge,caller=caller,recovery_factory=recovery_factory)
        if current is not None and (current['bridge'] is not bridge or current['caller'] is not caller
                or current['recovery_factory'] is not recovery_factory):
            raise ValueError('original checker dependencies cannot be replaced')
        self._checker_dependencies=value
        if self._controller.original_provenance().get('execution') is not None:self._bind_checker()

    def _bind_checker(self):
        value=getattr(self,'_checker_dependencies',None)
        if value is None:return
        self._controller.configure_native_capture(bridge=value['bridge'])
        self._controller.configure_native_check_driver(caller=value['caller'],recovery_factory=value['recovery_factory'],**self._worker)

    def tick_checker(self):
        return self._controller.tick_native_checker()

    def original_provenance(self):
        return self._controller.original_provenance()

    def configure_capture(self, *, bridge):
        """Trusted lifecycle dependency, re-supplied identically after restore."""
        return self._controller.configure_native_capture(bridge=bridge)

    def capture_inputs(self, *, handle, confirm):
        """Trusted explicit original capture only; does not run checker/submit."""
        return self._controller.capture_native_inputs({'handle':handle,'confirm':confirm})

    def configure_completion(self, *, reader, recovery, expected_result_sha256,
                             recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        """Trusted dependency ingress; never grants admission from a class/hash."""
        return self._controller.configure_native_completion(reader=reader,recovery=recovery,
            expected_result_sha256=expected_result_sha256,recovery_review_sha256=recovery_review_sha256,
            worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds)

    def close(self):
        self._controller.close()

    def configure_completion_observer(self, *, reader, observer, expected_result_sha256,
                                      recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        """Use the original internal executor; no new Worker or observer probe."""
        return self._controller.configure_native_completion_observer(reader=reader,observer=observer,
            expected_result_sha256=expected_result_sha256,recovery_review_sha256=recovery_review_sha256,
            worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
