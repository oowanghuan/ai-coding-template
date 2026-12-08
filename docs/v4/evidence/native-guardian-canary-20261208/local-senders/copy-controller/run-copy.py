"""One fixed static-copy SSH operation; no candidate import or activation.

Reviewed fixed installer source goes to Python stdin; password only through the local
controlling terminal. No password in argv, environment, files or captured output.
The original local operation is exclusive; unknown results are never retried.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import stat
import selectors
import signal
import sys
import time
from datetime import datetime, timezone

BASE=Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence/native-console-bridge-20261207/single-level-checker-guardian-local-senders-r1/copy-controller')
SOURCE_SHA='49d209ba3076d6354c7c1e37210a912556d9492e63ac0215f84f8154b8b26e9b'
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

SOURCE_BASE=Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence/native-console-bridge-20261207/single-level-checker-guardian-canary-source-r1/control')
SOURCE_MANIFEST_SHA='03295773e253d4a4a8fc5bfa7fa16234c71d04e518e54d3527e74586ee8d401c'

def source_binding():
    if digest(read(SOURCE_BASE.parent/'FILE-MANIFEST.json',131072))!=SOURCE_MANIFEST_SHA:
        raise ValueError('frozen canary source manifest drift')


def reconcile_binding(review):
    # This is independent review evidence over actual remote raw bytes, never
    # a local route observation, SSH stdin count or newly minted permission.
    audit_raw=read(BASE.parent/'readonly-reconciliation/review.json',65536)
    audit=json.loads(audit_raw)
    if (review.get('readonly_reconciliation_sha256')!=digest(audit_raw)
            or audit.get('decision')!='GO_EXACT_GUARDIAN_CANARY_READONLY_PREREQUISITES'
            or audit.get('source_manifest_sha256')!=SOURCE_MANIFEST_SHA
            or audit.get('reviewer')!='/root'
            or audit.get('remote_observed') is not True
            or audit.get('old_unknowns_preserved') is not True
            or audit.get('historical_failure_sha256')!='22690931abdbad7d3fe040b8d62744ba076a3397c2ee55456d06f18b218a66fd'
            or audit.get('historical_installation_sha256')!='9f0026b75accfc85c3fe34b6ca96622e0de978234eb0acb6eb98b14c6f5e26c1'
            or audit.get('historical_roots')!=[
                '/home/ubuntu/.local/state/v4-setup/protected-checker-parent-death-diagnostic-20261207',
                '/home/ubuntu/.local/state/v4-setup/protected-checker-parent-death-diagnostic-case-20261207']
            or audit.get('prospective_roots_absent') is not True
            or audit.get('runtime_pins_unchanged') is not True):
        raise ValueError('independently reconciled actual remote observations required')
    for name in ('remote-stdout.log','remote-stderr.log'):
        raw=read(BASE.parent/'readonly-reconciliation'/name,16777216 if name=='remote-stdout.log' else 16384)
        row=audit['raw_records'][name]
        if set(row)!={'sha256','bytes'} or type(row['bytes']) is not int or row['bytes']!=len(raw) or row['sha256']!=digest(raw):
            raise ValueError('original readonly evidence changed')
        if name=='remote-stdout.log' and not raw:raise ValueError('no remote observations')
    return digest(audit_raw)


def require(value):
    if not value:raise ValueError("fixed sender evidence required")

def read(path,limit):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        before=os.fstat(fd);require(stat.S_ISREG(before.st_mode) and before.st_uid==os.getuid() and before.st_nlink==1 and not before.st_mode&0o022 and before.st_size<=limit)
        raw=bytearray()
        while len(raw)<=limit:
            b=os.read(fd,min(65536,limit+1-len(raw)))
            if not b:break
            raw.extend(b)
        identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        require(len(raw)<=limit and identity(before)==identity(os.fstat(fd))==identity(os.stat(path,follow_symlinks=False)));return bytes(raw)
    finally:os.close(fd)

def main():
    if len(sys.argv) != 1 or Path(__file__).resolve() != BASE/'run-copy.py':
        raise ValueError('fixed sender entry only')
    source_binding()
    raw = read(SOURCE_BASE / 'install-fixed.py', 4*1048576)
    if digest(raw) != SOURCE_SHA:
        raise ValueError('exact independently reviewed observer required')
    # Runtime review is separate evidence, not a file created by this runner.
    review = json.loads((BASE / 'independent-preexecution' / 'review.json').read_bytes())
    if (review.get('decision') != 'GO_FIXED_GUARDIAN_CANARY_STATIC_COPY_ONCE'
            or review.get('source_sha256') != SOURCE_SHA
            or review.get('controller_sha256') != digest(Path(__file__).read_bytes())):
        raise ValueError('exact independent source/controller review required')
    reconciliation_sha=reconcile_binding(review)
    if review.get('source_manifest_sha256')!=SOURCE_MANIFEST_SHA or review.get('reviewer')!='/root':raise ValueError('exact new source scope review required')
    intent = dict(source_manifest_sha256=SOURCE_MANIFEST_SHA, readonly_reconciliation_sha256=reconciliation_sha,format='guardian-canary-static-copy-sender/1', state='intent', argv=ARGV,
        source_sha256=SOURCE_SHA, controller_sha256=digest(Path(__file__).read_bytes()),
        review_sha256=digest((BASE / 'independent-preexecution' / 'review.json').read_bytes()),
        started_at=stamp(), timeout_seconds=120, credential_recorded=False,
        remote_write_requested=True, provider=False, original_task_retried=False)
    save_new(BASE / 'static-copy-intent.json', (json.dumps(intent, indent=2) + '\n').encode())
    out, err = bytearray(), bytearray()
    result = dict(state='unknown', exit_code=None, stdin_sent_bytes=0,
        stdout_eof=False, stderr_eof=False, output_truncated=False,
        stdout_limit_bytes=16777216, stderr_limit_bytes=16384, remote_stop_claimed=False)
    process=None; stop=False; end=time.monotonic()+120
    def stop_requested(signum,frame):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGTERM,stop_requested);signal.signal(signal.SIGINT,stop_requested)
    try:
        source_binding()
        if reconcile_binding(review)!=reconciliation_sha or digest(read(SOURCE_BASE/'install-fixed.py',4*1048576))!=SOURCE_SHA:raise ValueError('original source/reconciliation changed')
        process=subprocess.Popen(ARGV,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            env={'HOME':'<ACCOUNT_HOME>','PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'C'},close_fds=True)
        with selectors.DefaultSelector() as selector:
            for stream in (process.stdin,process.stdout,process.stderr):os.set_blocking(stream.fileno(),False)
            selector.register(process.stdin,selectors.EVENT_WRITE,'stdin')
            selector.register(process.stdout,selectors.EVENT_READ,('stdout',out,16777216))
            selector.register(process.stderr,selectors.EVENT_READ,('stderr',err,16384))
            while selector.get_map():
                if stop or time.monotonic()>=end:raise TimeoutError('original static-copy SSH interrupted or timed out')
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
        save_new(BASE / ('static-copy-' + name + '.log'), raw)
        result[name+'_bytes'] = len(raw)
        result[name+'_sha256'] = digest(raw)
    result.update(finished_at=stamp(), intent_sha256=digest((BASE/'static-copy-intent.json').read_bytes()))
    save_new(BASE / 'static-copy-result.json', (json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(result))
    return 0 if result['state']=='returned' and result['exit_code']==0 and not result['output_truncated'] else 2

if __name__ == '__main__':
    raise SystemExit(main())
