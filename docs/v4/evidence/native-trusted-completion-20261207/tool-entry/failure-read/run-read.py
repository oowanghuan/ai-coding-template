"""One fixed readonly SSH observation; no remote deployment or candidate import.

Reviewed observer source goes to Python stdin; password only through the local
controlling terminal. No password in argv, environment, files or captured output.
The original local operation is exclusive; unknown results are never retried.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import selectors
import signal
import sys
import time
from datetime import datetime, timezone

BASE = Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence/native-console-bridge-20261207/native-admission-preparation/native-tool-entry-failure-read-source')
SOURCE_SHA = 'b810796486a150c03f9a479a9f23107dd6314c482808db57b47f414367af8926'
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
    if len(sys.argv) != 1 or Path(__file__).resolve() != BASE/'run-read.py':
        raise ValueError('fixed sender entry only')
    raw = (BASE / 'inspect-failed.py').read_bytes()
    if digest(raw) != SOURCE_SHA:
        raise ValueError('exact independently reviewed observer required')
    # Runtime review is separate evidence, not a file created by this runner.
    review = json.loads((BASE / 'independent-preexecution' / 'review.json').read_bytes())
    if (review.get('decision') != 'GO_FIXED_FAILED_TOOL_ENTRY_READONLY_ONCE'
            or review.get('source_sha256') != SOURCE_SHA
            or review.get('controller_sha256') != digest(Path(__file__).read_bytes())):
        raise ValueError('exact independent source/controller review required')
    intent = dict(format='native-tool-entry-failure-read-sender/1', state='intent', argv=ARGV,
        source_sha256=SOURCE_SHA, controller_sha256=digest(Path(__file__).read_bytes()),
        review_sha256=digest((BASE / 'independent-preexecution' / 'review.json').read_bytes()),
        started_at=stamp(), timeout_seconds=45, credential_recorded=False,
        remote_write_requested=False, provider=False, original_task_retried=False)
    save_new(BASE / 'readonly-intent.json', (json.dumps(intent, indent=2) + '\n').encode())
    out, err = bytearray(), bytearray()
    result = dict(state='unknown', exit_code=None, stdin_sent_bytes=0,
        stdout_eof=False, stderr_eof=False, output_truncated=False,
        stdout_limit_bytes=131072, stderr_limit_bytes=16384, remote_stop_claimed=False)
    process=None; stop=False; end=time.monotonic()+45
    def stop_requested(signum,frame):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGTERM,stop_requested);signal.signal(signal.SIGINT,stop_requested)
    try:
        process=subprocess.Popen(ARGV,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            env={'HOME':'<ACCOUNT_HOME>','PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'C'},close_fds=True)
        with selectors.DefaultSelector() as selector:
            for stream in (process.stdin,process.stdout,process.stderr):os.set_blocking(stream.fileno(),False)
            selector.register(process.stdin,selectors.EVENT_WRITE,'stdin')
            selector.register(process.stdout,selectors.EVENT_READ,('stdout',out,131072))
            selector.register(process.stderr,selectors.EVENT_READ,('stderr',err,16384))
            while selector.get_map():
                if stop or time.monotonic()>=end:raise TimeoutError('original readonly SSH interrupted or timed out')
                for key,_ in selector.select(min(.2,max(0,end-time.monotonic()))):
                    if key.data=='stdin':
                        offset=result['stdin_sent_bytes']
                        sent=os.write(key.fileobj.fileno(),raw[offset:offset+4096]);result['stdin_sent_bytes']+=sent
                        if result['stdin_sent_bytes']==len(raw):selector.unregister(key.fileobj);key.fileobj.close()
                    else:
                        name,buffer,limit=key.data
                        data=os.read(key.fileobj.fileno(),min(4096,limit-len(buffer)+1))
                        if not data:selector.unregister(key.fileobj);result[name+'_eof']=True
                        else:
                            remaining=limit-len(buffer);buffer.extend(data[:remaining])
                            if len(data)>remaining:
                                result['output_truncated']=True
                                raise ValueError('fixed output limit exceeded; retained prefix is incomplete')
            result.update(exit_code=process.wait(timeout=max(.001,end-time.monotonic())))
            if stop or time.monotonic()>=end:raise TimeoutError('original completion exceeded sender deadline')
            result['state']='returned'
    except BaseException as exc:
        result.update(error_type=type(exc).__name__)
    finally:
        result['client_cleanup_errors']=[]
        if process is not None:
            try:
                if process.poll() is None:process.kill()
            except BaseException as exc:result['client_cleanup_errors'].append(type(exc).__name__)
            try:process.wait(timeout=2)
            except BaseException as exc:result['client_cleanup_errors'].append(type(exc).__name__)
            for stream in (process.stdin,process.stdout,process.stderr):
                try:stream.close()
                except BaseException as exc:result['client_cleanup_errors'].append(type(exc).__name__)
            if result['client_cleanup_errors']:result['state']='unknown'
    for name, raw in [('stdout',out),('stderr',err)]:
        save_new(BASE / ('readonly-' + name + '.log'), raw)
        result[name+'_bytes'] = len(raw)
        result[name+'_sha256'] = digest(raw)
    result.update(finished_at=stamp(), intent_sha256=digest((BASE/'readonly-intent.json').read_bytes()))
    save_new(BASE / 'readonly-result.json', (json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(result))
    return 0 if result['state']=='returned' and result['exit_code']==0 and not result['output_truncated'] else 2

if __name__ == '__main__':
    raise SystemExit(main())
