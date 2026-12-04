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
no Store receipt stays blocked by ConsoleFlow. No provider, worker or service is
started here. ``writable_phase`` denotes the next request stage, not admission;
Store validates project pause/budget, scope and expiry again on the actual write.
"""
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
from framework.lite.console_quality import project_quality_view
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
                 artifact_root, fresh=False):
        self._pid = os.getpid()
        self._mutex = threading.RLock()
        self._closed = False
        self._failed = False
        self._directory_fd = None
        self._lock_fd = None
        self._tip = None
        self._latest = None
        self._flow = None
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
            bootstrap_id=bootstrap_id)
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
                original = copy.deepcopy(self._latest)
            self._flow = ConsoleFlow(root=self._root, project_id=project_id, actor=actor,
                allowed_paths=copy.deepcopy(allowed_paths), bootstrap_id=bootstrap_id,
                original_inputs=original, preserve=self._preserve, fresh=fresh)
            # Reconcile restored receipt/attempt relationships without mutation.
            self._flow.handle('describe', {})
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
        for sequence in range(1, head['sequence'] + 1):
            raw = self._read(self._version_name(sequence))
            record = _decode(raw)
            if (not isinstance(record, dict) or set(record) != {'format', 'sequence', 'previous_sha256', 'inputs'}
                    or record['format'] != 'console-input-version/1' or type(record['sequence']) is not int
                    or record['sequence'] != sequence or record['previous_sha256'] != previous
                    or not isinstance(record['inputs'], dict)):
                raise ValueError('original input chain is inconsistent')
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
            if action == 'quality-status':
                return self._quality_status(copy.deepcopy(payload), self._quality_observation)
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
        if type(payload) is not dict or set(payload) != {'handle'}:
            raise ValueError('quality handle only')
        before = self._flow.handle('status', payload)
        if before['registration']['status'] != 'committed' or before['consistency_error_count']:
            raise ValueError('registered consistent task required')
        raw = self._authority_bytes()
        state = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
        if state['store_id'] != self._flow.binding['store_id'] or state['revision'] != before['revision']:
            raise ValueError('authority identity changed')
        original = self._latest['registration']
        inputs = dict(original_delivery_requests=None, artifacts={}, expected_hashes={})
        if observation is not None:
            if observation['authority_sha256'] != _digest(raw) or observation['handle'] != payload['handle']:
                raise ValueError('quality observation stale; trusted refresh required')
            inputs = observation['inputs']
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
            return copy.deepcopy(dict(format='console-original-provenance/1',
                                      head=self._tip, inputs=self._latest))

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
            self._closed = True
            try:
                if self._lock_fd is not None:
                    # The last reference to this open description releases flock;
                    # a child retaining an inherited FD conservatively holds it.
                    os.close(self._lock_fd)
            finally:
                self._lock_fd = None
                if self._directory_fd is not None:
                    os.close(self._directory_fd)
                self._directory_fd = None

    def __enter__(self):
        self._alive()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
