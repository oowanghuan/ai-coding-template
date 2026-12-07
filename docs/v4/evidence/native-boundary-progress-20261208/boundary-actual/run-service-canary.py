"""Fixed corrected user-service no-model canary sender; no retry or automatic approval.

An independently supplied exact review must bind all files, including the
original admission bytes. Password is entered only through SSH's controlling
terminal. Candidate bytes are sent to the fixed remote Python stdin only.
"""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import selectors
import subprocess
import time

BASE = Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence/native-console-bridge-20261207/native-admission-preparation/native-tool-entry-boundary-canary-source')
SSH = ['/usr/bin/ssh', '-F', '/dev/null', '-T',
       '-o', 'BatchMode=no', '-o', 'PreferredAuthentications=password',
       '-o', 'PubkeyAuthentication=no', '-o', 'NumberOfPasswordPrompts=1',
       '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no',
       '-o', 'ClearAllForwardings=yes', '-o', 'ForwardAgent=no',
       '-o', 'ForwardX11=no', '-o', 'PermitLocalCommand=no',
       '-o', 'ProxyCommand=none', '-o', 'ControlMaster=no', '-o', 'ControlPath=none',
       '-o', 'ConnectTimeout=10', 'ubuntu@<UBUNTU_NODE>']
ENV = {'HOME': '<ACCOUNT_HOME>', 'PATH': '/usr/bin:/bin:/usr/sbin:/sbin', 'LANG': 'C'}
LIMITS = {'stdout': 6291456, 'stderr': 65536}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def save(name, raw):
    with (BASE / name).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(BASE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def main():
    manager = (BASE / 'remote-manager.py').read_bytes()
    controller = (BASE / 'canary.py').read_bytes()
    probe = (BASE / 'canary-probe.py').read_bytes()
    admission_raw = (BASE / 'service-admission.json').read_bytes()
    admission = json.loads(admission_raw)
    if admission_raw != json.dumps(admission,sort_keys=True,separators=(',',':'),allow_nan=False).encode():
        raise ValueError('exact canonical admission bytes required before SSH')
    review_raw = (BASE / 'independent-runtime' / 'review.json').read_bytes()
    review = json.loads(review_raw)
    pins = dict(manager_sha256=digest(manager), source_sha256=digest(controller), probe_sha256=digest(probe),
                sender_sha256=digest(Path(__file__).read_bytes()),
                admission_sha256=digest(admission_raw))
    if (review.get('decision') != 'GO_FIXED_NATIVE_TOOL_ENTRY_BOUNDARY_CRITERIA_ONCE'
            or any(review.get(key) != value for key, value in pins.items())
            or admission.get('source_sha256') != pins['source_sha256']
            or admission.get('probe_sha256') != pins['probe_sha256']
            or admission.get('operation_id') != 'native-tool-entry-boundary-20261207'
            or len(manager) > 262144 or len(controller) > 131072 or len(admission_raw) > 8192):
        raise ValueError('exact external review/admission required')
    created = datetime.fromisoformat(admission['created_at'].replace('Z', '+00:00')).timestamp()
    expiry = datetime.fromisoformat(admission['expires_at'].replace('Z', '+00:00')).timestamp()
    if not (created <= time.time() and 90 <= expiry - time.time() and 0 < expiry - created <= 600):
        raise ValueError('original admission window unavailable; no renewal')
    # SHA and standard base64 have no shell metacharacters. No caller arguments.
    command = '/usr/bin/python3.14 -I -B -S - ' + pins['admission_sha256'] + ' ' + base64.b64encode(admission_raw).decode('ascii')
    argv = SSH + [command]
    intent = dict(format='native-service-canary-sender/1', state='intent', started_at=stamp(),
                  pins=pins, review_sha256=digest(review_raw), argv=argv,
                  timeout_seconds=90, output_limits=LIMITS, model_calls=0,
                  original_task_retried=False, credential_recorded=False, local_cli_session=True, real_provider_calls=0, ephemeral=True)
    deadline = time.monotonic() + 90
    save('service-canary-sender-intent.json', encode(intent))
    output = {'stdout': bytearray(), 'stderr': bytearray()}
    result = dict(state='unknown', exit_code=None, remote_cleanup_inferred=False)
    process = None
    selector = selectors.DefaultSelector()
    try:
        if expiry - time.time() < 75 or deadline - time.monotonic() < 75:
            raise TimeoutError('durable intent consumed original launch window')
        process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, env=ENV)
        for stream, event, label in ((process.stdin, selectors.EVENT_WRITE, 'stdin'),
                                     (process.stdout, selectors.EVENT_READ, 'stdout'),
                                     (process.stderr, selectors.EVENT_READ, 'stderr')):
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, event, label)
        offset = 0
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('original SSH deadline exceeded')
            for key, _ in selector.select(min(remaining, 0.5)):
                label = key.data
                if label == 'stdin':
                    count = os.write(key.fd, manager[offset:offset + 8192])
                    offset += count
                    if offset == len(manager):
                        selector.unregister(key.fileobj)
                        key.fileobj.close()
                else:
                    raw = os.read(key.fd, min(8192, LIMITS[label] + 1 - len(output[label])))
                    if not raw:
                        selector.unregister(key.fileobj)
                        key.fileobj.close()
                    else:
                        output[label].extend(raw)
                        if len(output[label]) > LIMITS[label]:
                            raise ValueError(label + ' output limit exceeded')
        result['exit_code'] = process.wait(timeout=max(0.01, deadline - time.monotonic()))
        result['state'] = 'returned'
    except BaseException as exc:
        result['error_type'] = type(exc).__name__
    finally:
        cleanup_errors = []
        try:
            selector.close()
        except BaseException as exc:
            cleanup_errors.append('selector_close_' + type(exc).__name__)
        if process is not None:
            try:
                if process.poll() is None:
                    process.kill()  # Local SSH only; never claim this stopped remote writers.
                    process.wait(timeout=5)
            except BaseException as exc:
                cleanup_errors.append('local_ssh_stop_' + type(exc).__name__)
            for stream in (process.stdin, process.stdout, process.stderr):
                try:
                    if stream is not None and not stream.closed:
                        stream.close()
                except BaseException as exc:
                    cleanup_errors.append('stream_close_' + type(exc).__name__)
        for label, raw in output.items():
            result[label + '_sha256'] = digest(raw)
            result[label + '_bytes'] = len(raw)
            try:
                save('service-canary-sender-' + label + '.log', bytes(raw))
            except BaseException as exc:
                cleanup_errors.append(label + '_save_' + type(exc).__name__)
        if cleanup_errors:
            result['state'] = 'unknown'
        result['cleanup_errors'] = cleanup_errors
        result.update(finished_at=stamp(), intent_sha256=digest((BASE / 'service-canary-sender-intent.json').read_bytes()))
        save('service-canary-sender-result.json', encode(result))
    print(json.dumps(result))
    return 0 if result['state'] == 'returned' and result['exit_code'] == 0 else 2


if __name__ == '__main__':
    raise SystemExit(main())
