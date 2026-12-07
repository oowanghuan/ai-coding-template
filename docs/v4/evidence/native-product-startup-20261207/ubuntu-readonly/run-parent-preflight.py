"""One fixed parent metadata SSH observation; no remote deployment or candidate import.

Reviewed observer source goes to Python stdin; password only through the local
controlling terminal. No password in argv, environment, files or captured output.
The original local operation is exclusive; unknown results are never retried.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone

BASE = Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence/native-console-bridge-20261207/native-admission-preparation')
SOURCE_SHA = '07c7b2550d189f882de45eed03f4d5532c8e3db49e0afbd6b6e6d5339b09323f'
ARGV = ['/usr/bin/ssh', '-F', '/dev/null', '-T',
        '-o', 'BatchMode=no', '-o', 'PreferredAuthentications=password',
        '-o', 'PubkeyAuthentication=no', '-o', 'NumberOfPasswordPrompts=1',
        '-o', 'StrictHostKeyChecking=yes', '-o', 'UpdateHostKeys=no',
        '-o', 'ClearAllForwardings=yes', '-o', 'ForwardAgent=no',
        '-o', 'ForwardX11=no', '-o', 'PermitLocalCommand=no',
        '-o', 'ProxyCommand=none', '-o', 'ControlMaster=no', '-o', 'ControlPath=none',
        '-o', 'ConnectTimeout=10', 'ubuntu@<UBUNTU_NODE>', '/usr/bin/python3.14 -I -B -S -']

def stamp():
    return datetime.now(timezone.utc).isoformat()

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def save_new(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def main():
    raw = (BASE / 'parent-preflight.py').read_bytes()
    if digest(raw) != SOURCE_SHA:
        raise ValueError('exact independently reviewed observer required')
    # Runtime review is separate evidence, not a file created by this runner.
    review = json.loads((BASE / 'independent-parent-preflight' / 'review.json').read_bytes())
    if (review.get('decision') != 'GO_FIXED_PARENT_METADATA_ONCE'
            or review.get('source_sha256') != SOURCE_SHA
            or review.get('controller_sha256') != digest(Path(__file__).read_bytes())):
        raise ValueError('exact independent source/controller review required')
    intent = dict(format='native-parent-preflight-read/1', state='intent', argv=ARGV,
        source_sha256=SOURCE_SHA, controller_sha256=digest(Path(__file__).read_bytes()),
        review_sha256=digest((BASE / 'independent-parent-preflight' / 'review.json').read_bytes()),
        started_at=stamp(), timeout_seconds=45, credential_recorded=False,
        remote_write_requested=False, provider=False, original_task_retried=False)
    save_new(BASE / 'parent-preflight-intent.json', (json.dumps(intent, indent=2) + '\n').encode())
    out = err = b''
    result = dict(state='unknown', exit_code=None)
    try:
        process = subprocess.run(ARGV, input=raw, capture_output=True, timeout=45,
            env={'HOME':'<ACCOUNT_HOME>','PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'C'})
        out, err = process.stdout, process.stderr
        result.update(state='returned', exit_code=process.returncode)
    except subprocess.TimeoutExpired as exc:
        out, err = exc.stdout or b'', exc.stderr or b''
        result.update(error_type='TimeoutExpired')
    except BaseException as exc:
        result.update(error_type=type(exc).__name__)
    for name, raw in [('stdout',out),('stderr',err)]:
        save_new(BASE / ('parent-preflight-' + name + '.log'), raw)
        result[name+'_bytes'] = len(raw)
        result[name+'_sha256'] = digest(raw)
    result.update(finished_at=stamp(), intent_sha256=digest((BASE/'parent-preflight-intent.json').read_bytes()))
    save_new(BASE / 'parent-preflight-result.json', (json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(result))

if __name__ == '__main__':
    main()
