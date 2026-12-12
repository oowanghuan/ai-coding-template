"""One fixed original checker phase over the established strict SSH transport.

No credentials in stdin/argv/environment/logs: SSH alone reads password via TTY.
The sender does not generate review, registration, expiry or an operation retry.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import time
from datetime import datetime,timezone

BASE=Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence/native-console-bridge-20261207/single-level-checker-guardian-local-senders-r1/phase-transport')
SOURCE_SHA='2e28e3df6b07a44e6ac57a11013409198167d2aa246a3d105a71e8e55267ac61'
SLOTS=('positive', 'gate-eof', 'parent-death')
SSH=['/usr/bin/ssh','-F','/dev/null','-T','-o','BatchMode=no','-o','PreferredAuthentications=password',
 '-o','PubkeyAuthentication=no','-o','NumberOfPasswordPrompts=1','-o','StrictHostKeyChecking=yes',
 '-o','UpdateHostKeys=no','-o','ClearAllForwardings=yes','-o','ForwardAgent=no','-o','ForwardX11=no',
 '-o','PermitLocalCommand=no','-o','ProxyCommand=none','-o','ControlMaster=no','-o','ControlPath=none',
 '-o','ConnectTimeout=10','ubuntu@<UBUNTU_NODE>']

def require(value):
    if not value:raise ValueError('fixed independently reviewed phase required')
def digest(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def stamp():return datetime.now(timezone.utc).isoformat()
def parsed(raw):
    def pairs(items):
        out={}
        for k,v in items:require(k not in out);out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)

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

def save_new(path,raw):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,'wb') as stream:require(stream.write(raw)==len(raw));stream.flush();os.fsync(stream.fileno())
    parent=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(parent)
    finally:os.close(parent)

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


def main():
    require(len(sys.argv)==2 and sys.argv[1] in SLOTS and Path(__file__).resolve()==BASE/'run-phase.py')
    source_binding()
    slot=sys.argv[1];source=read(SOURCE_BASE/'remote-phase.py',131072);require(digest(source)==SOURCE_SHA)
    sender_sha=digest(read(Path(__file__),131072))
    source_review_raw=read(BASE/'sender-source-review/review.json',65536);source_review=parsed(source_review_raw)
    require(source_review.get('decision')=='GO_FIXED_GUARDIAN_PHASE_SENDER_SOURCE' and source_review.get('reviewer')=='/root' and source_review.get('source_sha256')==SOURCE_SHA and source_review.get('controller_sha256')==sender_sha)
    packet_path=BASE/'registrations'/(slot+'.json');packet_raw=read(packet_path,65536);packet=parsed(packet_raw)
    require(canonical(packet)==packet_raw and packet.get('format')=='fixed-guardian-canary-phase/1' and packet.get('slot')==slot)
    review_path=BASE/'phase-reviews'/(slot+'.json');review_raw=read(review_path,65536);review=parsed(review_raw)
    require(review.get('decision')=='GO_FIXED_GUARDIAN_CANARY_PHASE_ONCE' and review.get('reviewer')=='/root'
        and review.get('slot')==slot and review.get('source_sha256')==SOURCE_SHA
        and review.get('controller_sha256')==sender_sha and review.get('packet_sha256')==digest(packet_raw)
        and review.get('sender_source_review_sha256')==digest(source_review_raw))
    require(source_review.get('source_manifest_sha256')==SOURCE_MANIFEST_SHA and review.get('source_manifest_sha256')==SOURCE_MANIFEST_SHA)
    reconciliation_sha=reconcile_binding(review)
    launch_raw=base64.b64decode(packet['launch_base64'],validate=True);launch=parsed(launch_raw)
    require(digest(launch_raw)==packet['launch_sha256'])
    created=datetime.strptime(launch['created_at'],'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()
    expiry=datetime.strptime(launch['expires_at'],'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()
    require(0<expiry-created<=180 and created<=time.time() and expiry-time.time()>=150)
    packet_b64=base64.b64encode(packet_raw).decode();require(re.fullmatch('[A-Za-z0-9+/=]+',packet_b64))
    # Enum, hex digest and base64 are the only interpolated remote shell tokens.
    argv=SSH+['/usr/bin/python3.14 -I -B -S - '+slot+' '+digest(packet_raw)+' '+packet_b64]
    paths={key:BASE/(slot+'-sender-'+suffix) for key,suffix in [('intent','intent.json'),('stdout','stdout.log'),('stderr','stderr.log'),('result','result.json')]}
    require(all(not path.exists() and not path.is_symlink() for path in paths.values()))
    end=time.monotonic()+170;stop=False
    def interrupted(signum,frame):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted)
    intent={'source_manifest_sha256':SOURCE_MANIFEST_SHA,'readonly_reconciliation_sha256':reconciliation_sha,'format':'fixed-guardian-canary-phase-sender/1','state':'intent','slot':slot,'argv':argv,'source_sha256':SOURCE_SHA,'controller_sha256':sender_sha,'packet_sha256':digest(packet_raw),'review_sha256':digest(review_raw),'sender_source_review_sha256':digest(source_review_raw),'started_at':stamp(),'original_expires_at':launch['expires_at'],'timeout_seconds':170,'credential_recorded':False,'original_slot_retry':False}
    save_new(paths['intent'],canonical(intent))
    result={'state':'unknown','exit_code':None,'stdin_sent_bytes':0,'stdout_eof':False,'stderr_eof':False,'output_truncated':False,'stdout_limit_bytes':16777216,'stderr_limit_bytes':16384,'remote_stop_claimed':False,'client_cleanup_errors':[]}
    buffers={'stdout':bytearray(),'stderr':bytearray()};observed={'stdout':0,'stderr':0};process=None
    try:
        require(not stop and time.monotonic()<end and end-time.monotonic()>=150 and expiry-time.time()>=150)
        require(read(packet_path,65536)==packet_raw and read(review_path,65536)==review_raw and read(BASE/'sender-source-review/review.json',65536)==source_review_raw and digest(read(SOURCE_BASE/'remote-phase.py',131072))==SOURCE_SHA)
        require(not stop and end-time.monotonic()>=150 and expiry-time.time()>=150)
        source_binding();require(reconcile_binding(review)==reconciliation_sha)
        process=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            env={'HOME':'<ACCOUNT_HOME>','PATH':'/usr/bin:/bin:/usr/sbin:/sbin','LANG':'C'},close_fds=True)
        with selectors.DefaultSelector() as selector:
            for stream in (process.stdin,process.stdout,process.stderr):os.set_blocking(stream.fileno(),False)
            selector.register(process.stdin,selectors.EVENT_WRITE,'stdin')
            for name in buffers:selector.register(getattr(process,name),selectors.EVENT_READ,name)
            while selector.get_map():
                if stop or time.monotonic()>=end:raise TimeoutError('original SSH phase deadline')
                for key,_ in selector.select(min(.2,max(0,end-time.monotonic()))):
                    name=key.data
                    if name=='stdin':
                        offset=result['stdin_sent_bytes'];count=os.write(key.fd,source[offset:offset+4096]);result['stdin_sent_bytes']+=count
                        if result['stdin_sent_bytes']==len(source):selector.unregister(key.fileobj);key.fileobj.close()
                    else:
                        limit=result[name+'_limit_bytes'];b=os.read(key.fd,min(4096,limit-len(buffers[name])+1))
                        if not b:selector.unregister(key.fileobj);result[name+'_eof']=True;continue
                        observed[name]+=len(b);remaining=limit-len(buffers[name]);buffers[name].extend(b[:remaining])
                        if len(b)>remaining:result['output_truncated']=True;raise ValueError('original stream exceeds bound; prefix retained')
            result['exit_code']=process.wait(timeout=max(.001,end-time.monotonic()))
            require(not stop and time.monotonic()<end);result['state']='returned'
    except BaseException as exc:result['error_type']=type(exc).__name__
    finally:
        if process is not None:
            try:
                if process.poll() is None:process.kill()
            except BaseException as exc:result['client_cleanup_errors'].append({'step':'kill-original-SSH','type':type(exc).__name__})
            try:process.wait(timeout=2)
            except BaseException as exc:result['client_cleanup_errors'].append({'step':'wait-original-SSH','type':type(exc).__name__})
            for name in ('stdin','stdout','stderr'):
                try:getattr(process,name).close()
                except BaseException as exc:result['client_cleanup_errors'].append({'step':'close-'+name,'type':type(exc).__name__})
        for name,raw in buffers.items():
            result[name+'_bytes']=len(raw);result[name+'_observed_bytes']=observed[name];result[name+'_sha256']=digest(raw)
            try:save_new(paths[name],bytes(raw))
            except BaseException as exc:result['client_cleanup_errors'].append({'step':'preserve-'+name,'type':type(exc).__name__})
        if result['client_cleanup_errors']:result['state']='unknown'
    result.update(finished_at=stamp(),intent_sha256=digest(read(paths['intent'],131072)),slot=slot)
    save_new(paths['result'],canonical(result));print(json.dumps(result))
    return 0 if result['state']=='returned' and result['exit_code']==0 and not result['output_truncated'] else 2

if __name__=='__main__':raise SystemExit(main())
