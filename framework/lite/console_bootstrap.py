"""Durable original inputs for one trusted, cooperative console controller.

The caller supplies a FIXED, existing private artifact directory outside the
candidate project tree. Do not choose another directory/bootstrap to bypass an
existing controller or missing provenance. This is input evidence, not a task or
approval database: Store is the authority and retains its own CAS/receipts.

The lifecycle flock covers callers using this same directory on this host. It
does not fence arbitrary Store writers, native workers, other directories/hosts,
or a hostile process with this OS identity. The trusted caller still establishes
the unique controller, approval provenance, and suitable execution isolation.
Hashes detect inconsistent bytes; they do not authenticate approvals or prove
that a malicious actor has not replaced an entire internally consistent history.

Each complete version is immutable. The small atomic head is a provenance tip,
not task state. Unknown tails, temporary head files, gaps and changed bytes are
refused without cleanup or retries. A complete recovered attempted request with
no Store receipt stays blocked by ConsoleFlow. No service or provider is started
here. Fixed fixture execution additionally requires an explicitly supplied trusted
invocation dependency; that dependency does not prove environment admission.
``writable_phase`` denotes the next request stage, not admission;
Store validates project pause/budget, scope and expiry again on the actual write.
"""
import base64
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import threading

from framework.lite.console_flow import ConsoleFlow
from framework.lite.console_execution import ConsoleExecution
from framework.lite.console_native import ConsoleNativeExecution
from framework.lite.native_task import PROFILE
from framework.lite.console_quality import project_quality_view
from framework.lite.console_resources import project_resources
from framework.local.store import Store
from framework.local.storage import root_path


MAX_RECORD_BYTES = 1024 * 1024
MAX_VERSIONS = 1024
LOCK = 'lifecycle.lock'
HEADER = 'binding.json'
HEAD = 'head.json'


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode('utf-8') + b'\n'


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate provenance key')
        value[key] = item
    return value


def _decode(raw):
    def invalid(value):
        raise ValueError('non-finite provenance number')
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique, parse_constant=invalid)
    if _canonical(value) != raw:
        raise ValueError('noncanonical or damaged original provenance')
    return value


class ConsoleBootstrap:
    """Trusted controller API; only ``handle`` may be connected to a transport.

    fresh=True requires an unused directory (an existing empty lock is allowed).
    Recovery requires the original fixed parameters and the complete latest
    input chain. ``provide_authorization`` and ``original_provenance`` MUST NOT
    be browser routes. Close or use a context manager to release the single-writer
    lock. Construction errors close descriptors but never erase failed evidence.
    """
    def __init__(self, *, root, project_id, actor, allowed_paths, bootstrap_id,
                 artifact_root, fresh=False, task_profile=None):
        if task_profile not in (None, PROFILE):
            raise ValueError('unsupported trusted task profile')
        self._task_profile = task_profile
        self._pid = os.getpid()
        self._mutex = threading.RLock()
        self._closed = False
        self._failed = False
        self._directory_fd = None
        self._lock_fd = None
        self._tip = None
        self._latest = None
        self._flow = None
        self._execution = None
        self._quality_observation = None
        if type(fresh) is not bool:
            raise ValueError('explicit boolean fresh mode required')
        self._root = root_path(root).resolve(strict=True)
        self._directory = root_path(artifact_root).resolve(strict=True)
        if (self._root == self._directory or self._root in self._directory.parents
                or self._directory in self._root.parents):
            raise ValueError('dedicated artifact directory must be outside the project tree')
        # These values originate solely in a trusted bootstrap, never a browser.
        self._binding = dict(format='console-bootstrap-binding/1', root=str(self._root),
            project_id=project_id, actor=actor, allowed_paths=copy.deepcopy(allowed_paths),
            bootstrap_id=bootstrap_id, **({'task_profile': task_profile} if task_profile else {}))
        self._header_raw = _canonical(self._binding)
        if len(self._header_raw) > MAX_RECORD_BYTES:
            raise ValueError('bounded trusted binding required')
        try:
            self._directory_fd = os.open(self._directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
            self._directory_identity = self._directory_stat(os.fstat(self._directory_fd))
            self._lock_fd = os.open(LOCK, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC,
                                    0o600, dir_fd=self._directory_fd)
            self._lock_identity = self._file_stat(os.fstat(self._lock_fd))
            if os.fstat(self._lock_fd).st_size != 0:
                raise ValueError('lifecycle lock content must be empty')
            fcntl.flock(self._lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._identity_check()
            os.fsync(self._directory_fd)
            if fresh:
                if set(os.listdir(self._directory_fd)) != {LOCK}:
                    raise ValueError('fresh creation would replace existing provenance')
                self._create(HEADER, self._header_raw)
                os.fsync(self._directory_fd)
                original = None
            else:
                self._tip, self._latest = self._read_chain()
                original = copy.deepcopy(self._flow_inputs())
            self._flow = ConsoleFlow(root=self._root, project_id=project_id, actor=actor,
                allowed_paths=copy.deepcopy(allowed_paths), bootstrap_id=bootstrap_id,
                original_inputs=original, preserve=self._preserve_flow, fresh=fresh, task_profile=task_profile)
            # Reconcile restored receipt/attempt relationships without mutation.
            self._flow.handle('describe', {})
            execution_class = ConsoleNativeExecution if task_profile else ConsoleExecution
            self._execution = execution_class(root=self._root, flow_inputs=self._flow_inputs,
                flow_status=lambda payload: self._flow.handle('status', payload),
                original=copy.deepcopy(self._execution_inputs()), preserve=self._preserve_execution)
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _directory_stat(info):
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) & 0o077):
            raise ValueError('artifact directory must be private and owned by this controller user')
        return info.st_dev, info.st_ino

    @staticmethod
    def _file_stat(info):
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) & 0o077):
            raise ValueError('artifact must be private, single-link, owned regular file')
        return info.st_dev, info.st_ino

    def _alive(self):
        # Check BEFORE locking: an inherited Python lock may belong to a vanished
        # parent thread after fork. The child must never use or unlock this writer.
        if os.getpid() != self._pid:
            raise ValueError('inherited controller cannot be used after fork')
        if self._closed or self._failed:
            raise ValueError('controller closed or provenance outcome unknown')

    def _identity_check(self):
        self._alive()
        if root_path(self._directory).resolve(strict=True) != self._directory:
            raise ValueError('artifact directory path changed')
        current = os.stat(self._directory, follow_symlinks=False)
        if (self._directory_stat(current) != self._directory_identity
                or self._directory_stat(os.fstat(self._directory_fd)) != self._directory_identity):
            raise ValueError('artifact directory identity changed')
        lock = os.stat(LOCK, dir_fd=self._directory_fd, follow_symlinks=False)
        if (self._file_stat(lock) != self._lock_identity
                or self._file_stat(os.fstat(self._lock_fd)) != self._lock_identity or lock.st_size != 0):
            raise ValueError('lifecycle lock inode changed')

    def _read(self, name):
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                     dir_fd=self._directory_fd)
        try:
            before = os.fstat(fd)
            identity = self._file_stat(before)
            if before.st_size > MAX_RECORD_BYTES:
                raise ValueError('provenance record exceeds its bound')
            parts = []
            remaining = MAX_RECORD_BYTES + 1
            while remaining:
                part = os.read(fd, min(65536, remaining))
                if not part:
                    break
                parts.append(part); remaining -= len(part)
            raw = b''.join(parts)
            after = os.fstat(fd)
            path = os.stat(name, dir_fd=self._directory_fd, follow_symlinks=False)
            if (self._file_stat(after) != identity or self._file_stat(path) != identity
                    or len(raw) != before.st_size or before.st_size != after.st_size
                    or before.st_mtime_ns != after.st_mtime_ns or before.st_ctime_ns != after.st_ctime_ns):
                raise ValueError('original provenance changed during read')
            return raw
        finally:
            os.close(fd)

    def _create(self, name, raw):
        if len(raw) > MAX_RECORD_BYTES:
            raise ValueError('provenance record exceeds its bound')
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                     0o600, dir_fd=self._directory_fd)
        try:
            identity = self._file_stat(os.fstat(fd))
            remaining = memoryview(raw)
            while remaining:
                written = os.write(fd, remaining)
                if written <= 0:
                    raise OSError('short provenance write')
                remaining = remaining[written:]
            os.fsync(fd)
            if (self._file_stat(os.fstat(fd)) != identity
                    or self._file_stat(os.stat(name, dir_fd=self._directory_fd, follow_symlinks=False)) != identity):
                raise ValueError('new provenance file identity changed')
        finally:
            os.close(fd)

    @staticmethod
    def _version_name(sequence):
        return 'request-%08d.json' % sequence

    def _read_chain(self):
        self._identity_check()
        header = self._read(HEADER)
        if header != self._header_raw:
            raise ValueError('trusted bootstrap binding differs from original provenance')
        head_raw = self._read(HEAD)
        head = _decode(head_raw)
        if (not isinstance(head, dict) or set(head) != {'format', 'sequence', 'sha256'}
                or head['format'] != 'console-input-head/1' or type(head['sequence']) is not int
                or not 1 <= head['sequence'] <= MAX_VERSIONS
                or not isinstance(head['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', head['sha256'])):
            raise ValueError('invalid original provenance head')
        names = {LOCK, HEADER, HEAD} | {self._version_name(i) for i in range(1, head['sequence'] + 1)}
        if set(os.listdir(self._directory_fd)) != names:
            raise ValueError('missing sequence, unknown tail or unexpected provenance entry')
        previous = _digest(header)
        latest = None
        seen_execution_envelope = False
        capture_observation = None
        native_history = None
        for sequence in range(1, head['sequence'] + 1):
            raw = self._read(self._version_name(sequence))
            record = _decode(raw)
            if (not isinstance(record, dict) or set(record) != {'format', 'sequence', 'previous_sha256', 'inputs'}
                    or record['format'] != 'console-input-version/1' or type(record['sequence']) is not int
                    or record['sequence'] != sequence or record['previous_sha256'] != previous
                    or not isinstance(record['inputs'], dict)):
                raise ValueError('original input chain is inconsistent')
            inputs = record['inputs']
            if inputs.get('format') == 'console-bootstrap-inputs/2':
                if (set(inputs) != {'format', 'flow', 'execution'} or type(inputs['flow']) is not dict
                        or inputs['flow'].get('format') != 'console-flow-inputs/1'
                        or type(inputs['execution']) is not dict):
                    raise ValueError('damaged historical execution envelope')
                seen_execution_envelope = True
                execution = inputs['execution']
                if execution.get('format') in ('console-native-execution/1','console-native-execution/2','console-native-execution/3'):
                    from framework.lite.console_native import validate_native_transition
                    validate_native_transition(native_history, execution)
                    native_history = copy.deepcopy(execution)
                    from framework.lite.native_capture import validate_transition
                    current = execution.get('observation')
                    validate_transition(capture_observation,current)
                    capture_observation = current
                elif capture_observation is not None or native_history is not None:
                    raise ValueError('original capture history cannot change execution profile')
            elif inputs.get('format') != 'console-flow-inputs/1' or seen_execution_envelope:
                raise ValueError('unknown or downgraded original input history')
            previous = _digest(raw)
            latest = record['inputs']
        if previous != head['sha256'] or self._read(HEAD) != head_raw or self._read(HEADER) != header:
            raise ValueError('original provenance head changed or does not bind latest version')
        self._identity_check()
        return head, latest

    def _check_current(self):
        try:
            head, latest = self._read_chain()
            if head != self._tip or latest != self._latest:
                raise ValueError('original input chain changed outside this controller')
        except BaseException:
            self._failed = True
            raise

    def _flow_inputs(self):
        """Legacy flow bytes remain intact; v2 only wraps additional provenance."""
        value = self._latest
        if type(value) is not dict:
            raise ValueError('original flow inputs missing')
        if value.get('format') == 'console-flow-inputs/1':
            return copy.deepcopy(value)
        if (value.get('format') != 'console-bootstrap-inputs/2'
                or set(value) != {'format', 'flow', 'execution'}
                or type(value['flow']) is not dict or value['flow'].get('format') != 'console-flow-inputs/1'
                or type(value['execution']) is not dict):
            raise ValueError('unknown or damaged bootstrap input envelope; no legacy fallback')
        return copy.deepcopy(value['flow'])

    def _execution_inputs(self):
        self._flow_inputs()  # Also validates v2; never silently treats malformed v2 as v1.
        return copy.deepcopy(self._latest['execution']) if self._latest['format'] == 'console-bootstrap-inputs/2' else None

    def _preserve_flow(self, inputs):
        if self._latest is not None and self._latest.get('format') == 'console-bootstrap-inputs/2':
            # A registered/authorized flow cannot be replaced once execution is bound.
            if inputs != self._flow_inputs():
                raise ValueError('original flow is immutable after fixture execution binding')
            return self._preserve(dict(format='console-bootstrap-inputs/2', flow=copy.deepcopy(inputs),
                                       execution=self._execution_inputs()))
        return self._preserve(inputs)

    def _preserve_execution(self, inputs):
        if self._task_profile == PROFILE:
            from framework.lite.console_native import validate_native_transition
            validate_native_transition(self._execution_inputs(),inputs)
        return self._preserve(dict(format='console-bootstrap-inputs/2', flow=self._flow_inputs(),
                                   execution=copy.deepcopy(inputs)))

    def _preserve(self, inputs):
        # ConsoleFlow calls only under this controller's reentrant lifecycle lock.
        self._alive()
        try:
            self._identity_check()
            if self._tip is None:
                if (set(os.listdir(self._directory_fd)) != {LOCK, HEADER}
                        or self._read(HEADER) != self._header_raw):
                    raise ValueError('unknown initial provenance state')
                sequence, previous = 1, _digest(self._header_raw)
            else:
                self._check_current()
                sequence, previous = self._tip['sequence'] + 1, self._tip['sha256']
            if sequence > MAX_VERSIONS:
                raise ValueError('input version bound reached; preserve existing history')
            raw = _canonical(dict(format='console-input-version/1', sequence=sequence,
                                  previous_sha256=previous, inputs=copy.deepcopy(inputs)))
            head = dict(format='console-input-head/1', sequence=sequence, sha256=_digest(raw))
            self._create(self._version_name(sequence), raw)
            os.fsync(self._directory_fd)
            pending = '.pending-head-%08d.json' % sequence
            self._create(pending, _canonical(head))
            os.fsync(self._directory_fd)
            self._identity_check()
            if self._tip is not None:
                if self._read(HEAD) != _canonical(self._tip):
                    raise ValueError('provenance head changed before publication')
            else:
                # No overwrite on initial publication, including an unexpected
                # path inserted by a writer not observing the lifecycle lock.
                if HEAD in os.listdir(self._directory_fd):
                    raise ValueError('unexpected initial provenance head')
            os.rename(pending, HEAD, src_dir_fd=self._directory_fd, dst_dir_fd=self._directory_fd)
            os.fsync(self._directory_fd)
            # A failed check leaves evidence and never tells Store to proceed.
            verified_head, verified_inputs = self._read_chain()
            if verified_head != head or verified_inputs != inputs:
                raise ValueError('new provenance could not be verified')
            self._tip, self._latest = head, copy.deepcopy(inputs)
            return True
        except BaseException:
            self._failed = True
            raise

    def handle(self, action, payload):
        self._alive()
        with self._mutex:
            self._alive()
            self._check_current()
            if action == 'resource-status':
                if type(payload) is not dict or payload:
                    raise ValueError('resource observation has no browser parameters')
                before = self._authority_bytes()
                observed = Store(self._root).inspect()
                result = project_resources(observed, self._binding['project_id'], task_profile=self._task_profile)
                if before != self._authority_bytes() or json.loads(before) != observed['state']:
                    raise ValueError('resource authority changed during observation')
                return result
            if action in ('native-status', 'execute-native', 'collect-native'):
                if self._task_profile != PROFILE:
                    raise ValueError('native profile required')
                if action == 'native-status': return self._execution.status(copy.deepcopy(payload))
                if action == 'execute-native': return self._execution.execute(copy.deepcopy(payload))
                return self._execution.collect(copy.deepcopy(payload))
            if self._task_profile and action in ('quality-status', 'execution-status', 'execute-fixture'):
                raise ValueError('synthetic fixture route is unavailable for native tasks')
            if action == 'quality-status':
                return self._quality_status(copy.deepcopy(payload), self._quality_observation)
            if action == 'execution-status':
                return self._execution.status(copy.deepcopy(payload))
            if action == 'execute-fixture':
                return self._execution.execute(copy.deepcopy(payload))
            return self._flow.handle(action, copy.deepcopy(payload))

    def _authority_bytes(self):
        # Fixed Store authority only. No caller/browser-supplied path, no lock
        # creation, and no artifact path traversal. Cooperative writer scope.
        root_fd = os.open(self._root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            directory_fd = os.open('.ai-org', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=root_fd)
            try:
                fd = os.open('state.json', os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory_fd)
                try:
                    before = os.fstat(fd)
                    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > 4 * 1024 * 1024:
                        raise ValueError('invalid authority observation')
                    chunks = []; size = 0
                    while True:
                        chunk = os.read(fd, min(65536, 4 * 1024 * 1024 + 1 - size))
                        if not chunk:
                            break
                        chunks.append(chunk); size += len(chunk)
                        if size > 4 * 1024 * 1024:
                            raise ValueError('authority observation too large')
                    after = os.fstat(fd)
                    if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                        raise ValueError('authority changed during read')
                    return b''.join(chunks)
                finally:
                    os.close(fd)
            finally:
                os.close(directory_fd)
        finally:
            os.close(root_fd)

    def _quality_status(self, payload, observation):
        if self._task_profile:
            raise ValueError('native checks require a separate completion producer')
        if type(payload) is not dict or set(payload) != {'handle'}:
            raise ValueError('quality handle only')
        before = self._flow.handle('status', payload)
        if before['registration']['status'] != 'committed' or before['consistency_error_count']:
            raise ValueError('registered consistent task required')
        raw = self._authority_bytes()
        state = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
        if state['store_id'] != self._flow.binding['store_id'] or state['revision'] != before['revision']:
            raise ValueError('authority identity changed')
        original = self._flow_inputs()['registration']
        inputs = dict(original_delivery_requests=None, artifacts={}, expected_hashes={})
        if observation is not None:
            if observation['authority_sha256'] != _digest(raw) or observation['handle'] != payload['handle']:
                raise ValueError('quality observation stale; trusted refresh required')
            inputs = observation['inputs']
        elif self._execution.inputs is not None and any(
                row['request']['step'] == 'export' for row in self._execution.inputs['operations']):
            # An existing export attempt must be reconciled, never represented
            # as missing. capture checks the original observed requests again.
            original_export = self._execution.capture(handle=payload['handle'])
            captured = original_export['captured']
            if captured['authority_sha256'] != _digest(raw):
                raise ValueError('export and quality authority observations differ')
            exported = _canonical(dict(format='lite-delivery-export/1', binding=captured['binding'],
                authority_sha256=captured['authority_sha256'],
                content_base64=base64.b64encode(captured['delivery_bytes']).decode('ascii'),
                evidence_level='synthetic_fixture', provider_live=False, engineering_accepted=False,
                acceptance_status='awaiting_independent_collector_and_gate', authority_written=False))
            inputs = dict(original_delivery_requests=original_export['original_delivery_requests'],
                          artifacts={'export': exported}, expected_hashes={'export': _digest(exported)})
        result = project_quality_view(project_id=self._binding['project_id'], wp_id=before['wp_id'],
            registration_request={key: copy.deepcopy(original[key]) for key in ('operation_id', 'payload')},
            authority_bytes=raw, **inputs)
        # This detects changes across our cooperative observation, not hostile
        # rollback or a globally atomic multi-file snapshot. Pinned artifact
        # bytes come from the trusted ingress below and are never opened here.
        if self._flow.handle('status', payload) != before or self._authority_bytes() != raw:
            raise ValueError('authority changed during quality observation')
        self._check_current()
        return result

    def provide_quality_observation(self, *, handle, authority_sha256,
                                    original_delivery_requests=None, artifacts=None, expected_hashes=None):
        """Trusted immutable byte ingress; NEVER expose as a browser route.

        The admitted caller supplies protected artifacts/original requests and
        the exact original authority digest. This is an in-memory observation,
        not durable authority. On restart artifacts are missing until supplied
        again; changed Store bytes require a fresh trusted observation. No Gate,
        collector, signature, acceptance write or path loader is invoked here.
        """
        self._alive()
        with self._mutex:
            self._alive(); self._check_current()
            if type(authority_sha256) is not str or re.fullmatch('[0-9a-f]{64}', authority_sha256) is None:
                raise ValueError('exact authority digest required')
            observation = copy.deepcopy(dict(handle=handle, authority_sha256=authority_sha256,
                inputs=dict(original_delivery_requests=original_delivery_requests,
                            artifacts={} if artifacts is None else artifacts,
                            expected_hashes={} if expected_hashes is None else expected_hashes)))
            result = self._quality_status(dict(handle=handle), observation)
            self._quality_observation = observation
            return result

    def provide_authorization(self, *, handle, original_request):
        """Trusted approval ingress; never expose as a browser route."""
        self._alive()
        with self._mutex:
            self._alive()
            self._check_current()
            return self._flow.provide_authorization(handle=handle, original_request=copy.deepcopy(original_request))

    def original_provenance(self):
        """Trusted read-only original requests for later export, not public status."""
        self._alive()
        with self._mutex:
            self._alive()
            self._check_current()
            value = dict(format='console-original-provenance/1', head=self._tip, inputs=self._flow_inputs())
            execution = self._execution_inputs()
            if execution is not None:
                value['execution'] = execution
            return copy.deepcopy(value)

    def configure_native_execution(self, *, worker_id, session_id, actor, launcher, lease_seconds=600):
        """Trusted concrete ProcessExecutor composition; never a browser route.

        This does not admit an environment or create an independent completion
        recorder. The original finite grant and exact profile must already exist.
        """
        self._alive()
        with self._mutex:
            self._alive(); self._check_current()
            if self._task_profile != PROFILE:
                raise ValueError('native profile required')
            return self._execution.configure(worker_id=worker_id, session_id=session_id,
                actor=actor, launcher=launcher, lease_seconds=lease_seconds)

    def configure_native_capture(self, *, bridge):
        """Trusted protected exporter dependency; never browser configuration."""
        self._alive()
        with self._mutex:
            self._alive(); self._check_current()
            if self._task_profile != PROFILE:
                raise ValueError('native profile required')
            # This journal has a strict file set; raw captures belong outside it.
            from framework.lite.native_capture import NativeCaptureBridge
            if type(bridge) is not NativeCaptureBridge:
                raise ValueError('fixed native capture bridge required')
            if bridge.export_root==self._directory or self._directory in bridge.export_root.parents or bridge.export_root in self._directory.parents:
                raise ValueError('capture cannot overlap bootstrap provenance')
            return self._execution.configure_capture(bridge)

    def capture_native_inputs(self, payload):
        """Explicit trusted call using only original handle/confirm, no HTTP route."""
        self._alive()
        with self._mutex:
            self._alive(); self._check_current()
            if self._task_profile != PROFILE:
                raise ValueError('native profile required')
            return self._execution.capture_inputs(copy.deepcopy(payload))

    def configure_native_completion(self, *, reader, recovery, expected_result_sha256,
                                    recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        """Trusted fixed result/stop dependencies; never a browser configuration.

        The caller independently admits and protects these domains. This method
        only binds original dependencies, not a new grant or a proof of admission.
        """
        self._alive()
        with self._mutex:
            self._alive(); self._check_current()
            if self._task_profile != PROFILE: raise ValueError('native profile required')
            from framework.lite.native_check_result import NativeCheckResultReader
            if type(reader) is not NativeCheckResultReader: raise ValueError('fixed native reader required')
            if reader.output==self._directory or self._directory in reader.output.parents or reader.output in self._directory.parents:
                raise ValueError('checker output cannot overlap bootstrap provenance')
            return self._execution.configure_completion(reader=reader,recovery=recovery,
                expected_result_sha256=expected_result_sha256,recovery_review_sha256=recovery_review_sha256,
                worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds)

    def configure_native_check_driver(self, **dependencies):
        """Trusted dependency composition only; never an HTTP route."""
        self._alive()
        with self._mutex:
            self._alive();self._check_current()
            if self._task_profile!=PROFILE:raise ValueError('native profile required')
            return self._execution.configure_check_driver(**dependencies)

    def tick_native_checker(self):
        """The existing service loop observes an already confirmed finite request."""
        self._alive()
        with self._mutex:
            self._alive();self._check_current()
            if self._task_profile!=PROFILE:raise ValueError('native profile required')
            try:self._execution.tick_checker()
            except (ValueError,KeyError,OSError,TypeError):
                # Driver preserves unknown before this projection. Never retry
                # an effect or hide the original attempt by replacing its ID.
                return False
            return True

    def configure_native_completion_observer(self, *, reader, observer, expected_result_sha256,
                                            recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        """Trusted fixed composition; never expose executor or observer via RPC."""
        self._alive()
        with self._mutex:
            self._alive(); self._check_current()
            if self._task_profile != PROFILE: raise ValueError('native profile required')
            from framework.lite.native_check_result import NativeCheckResultReader
            if type(reader) is not NativeCheckResultReader: raise ValueError('fixed native reader required')
            if reader.output==self._directory or self._directory in reader.output.parents or reader.output in self._directory.parents:
                raise ValueError('checker output cannot overlap bootstrap provenance')
            return self._execution.configure_completion_observer(reader=reader,observer=observer,
                expected_result_sha256=expected_result_sha256,recovery_review_sha256=recovery_review_sha256,
                worker_id=worker_id,session_id=session_id,actor=actor,lease_seconds=lease_seconds)

    def configure_fixture_execution(self, *, worker_id, session_id, actor, path, content, invoke,
                                    lease_seconds=180, timeout=20):
        """Trusted fixed fixture and admitted-launcher dependency, NEVER browser RPC.

        callable(invoke) establishes only an injected dependency, not OS admission.
        The trusted caller must separately supply the reviewed actual environment;
        current failed M5 isolation is not made safe by this method or its fields.
        Restoration requires the identical binding and a fresh trusted callback;
        no callback is persisted or recreated from data/boolean/environment flags.
        """
        self._alive()
        with self._mutex:
            self._alive(); self._check_current()
            if self._task_profile:
                raise ValueError('native task cannot configure synthetic execution')
            return self._execution.configure(worker_id=worker_id, session_id=session_id, actor=actor,
                path=path, content=content, invoke=invoke, lease_seconds=lease_seconds, timeout=timeout)

    def captured_fixture_delivery(self, *, handle):
        """Trusted byte handoff for existing quality tooling; not a public route."""
        self._alive()
        with self._mutex:
            self._alive(); self._check_current()
            if self._task_profile:
                raise ValueError('native completion producer unavailable')
            return self._execution.capture(handle=handle)

    def close(self):
        if os.getpid() != self._pid:
            # close() in a child must not LOCK_UN the inherited open description:
            # that would release the parent's flock. Only drop child's references.
            for name in ('_lock_fd', '_directory_fd'):
                fd = getattr(self, name, None)
                if fd is not None:
                    os.close(fd); setattr(self, name, None)
            self._closed = True
            return
        with self._mutex:
            if self._closed:
                return
            try:
                if self._task_profile==PROFILE and self._execution is not None:
                    self._execution.close_checker()
            finally:
                self._closed = True
                try:
                    if self._lock_fd is not None:
                        # Last open-description reference releases the lock.
                        os.close(self._lock_fd)
                finally:
                    self._lock_fd = None
                    if self._directory_fd is not None:os.close(self._directory_fd)
                    self._directory_fd = None

    def __enter__(self):
        self._alive()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
