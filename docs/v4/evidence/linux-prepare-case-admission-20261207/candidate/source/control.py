"""SOURCE ONLY: fixed outside-repository Linux document orchestration.

This file is not promoted or an execution approval. It never imports candidate
modules. A trusted foreground must independently register original review/input
pins. Configuration hashes correlate those records; they do not grant authority.
Bootstrap is before, and never resets, the one original preparation window.
"""
import base64
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import selectors
import signal
import stat
import subprocess
import sys
import time

HOME = Path('<ACCOUNT_HOME>')
DOMAIN = HOME / '.codex/v4-project-lead/wp303-evidence/linux-quality-recorder-domain-20261207'
PRODUCT = HOME / '.codex/v4-project-lead/wp303-evidence/linux-quality-recorder-20261207'
T = PRODUCT / 'T'
CONTROL = DOMAIN / 'control.py'
RUNNER = DOMAIN / 'postprocess-runner.py'
RECORDER = PRODUCT / 'recorder.py'
PYTHON = '/usr/bin/python3'
PYTHON_SHA = 'ed6f5284033aa2aae6a58427c25ba3ab119947b40365627b24e5d51a4b70a1cd'
RECORDER_SHA = '49f6d5700f7ee6983b8c642ba32bdc85e64543278fe2d35e62f990cb55179b54'
DOCKER = '/usr/local/bin/docker'
DOCKER_TARGET = Path('/Applications/Docker.app/Contents/Resources/bin/docker')
DOCKER_SHA = 'd47e67dc2187c8e9ea2bf9cb83f1fd4b7cfce95a34acaf9c31b6c38328b1efc9'
BASE_IMAGE = 'sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4'
CONFIG = DOMAIN / 'control-input.json'
JOURNAL = DOMAIN / 'operation.json'
LOGS = DOMAIN / 'control-logs'
OPERATION = 'linux-quality-recorder-domain-20261207'
RUN_ID = 'linux-document-retained-20261207'
CASE_ID = 'document-acceptance'
PHASES = ('bootstrap', 'prepare', 'handoff', 'record', 'aggregate', 'gate', 'retire')
OUTPUTS = {
    'bootstrap': {'capsule.json','oracle.json','runtime-input.json','source-provenance.json',
        'subject/artifact.txt','subject/check.py','subject/delivery-binding.json',
        'git-records/commit.raw','git-records/tree.raw','git-records/commands.json','git-records/tree-command.json'},
    'handoff': {'plan.json'},
    'aggregate': {'aggregation-intent.json','evidence.json'},
    'gate': {'gate-report.json'},
}
STOP = [False]
HASH = re.compile('[0-9a-f]{64}')


def container_absent(code, stdout, stderr, identity):
    """Only complete known Docker absence records for the original full CID."""
    return (type(code) is int and code == 1 and type(identity) is str
        and re.fullmatch('[0-9a-f]{64}', identity) is not None
        and type(stdout) is bytes and stdout == b'[]\n' and type(stderr) is bytes
        and stderr in (('Error: No such object: ' + identity + '\n').encode(),
                       ('error: no such object: ' + identity + '\n').encode()))


def image_absent(code, stdout, stderr, identity):
    """No substring matching, normalization, or acceptance of another image."""
    return (type(code) is int and code == 1 and type(identity) is str
        and re.fullmatch('sha256:[0-9a-f]{64}', identity) is not None
        and type(stdout) is bytes and stdout == b'[]\n' and type(stderr) is bytes
        and stderr in (('Error: No such image: ' + identity + '\n').encode(),
                       ('Error response from daemon: No such image: ' + identity + '\n').encode()))


def require(value):
    if not value: raise ValueError('fixed orchestration boundary or original observation rejected')


def sha(raw): return hashlib.sha256(raw).hexdigest()
def canonical(value): return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def utc(): return datetime.now(timezone.utc).isoformat()


def parsed(raw):
    def pairs(items):
        value={}
        for key,item in items:require(key not in value);value[key]=item
        return value
    def bad(_):raise ValueError('nonfinite input')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)


def pin(value):require(type(value) is str and HASH.fullmatch(value));return value


def regular(path,limit=2*1024*1024,system_python=False):
    path=Path(path);require(path.is_absolute() and path.resolve()==path
        and not any(p.is_symlink() for p in (path,*path.parents)))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_size<=limit)
        if system_python:
            require(path==Path(PYTHON) and before.st_uid==0 and not before.st_mode&0o022)
        else:require(before.st_nlink==1)
        with os.fdopen(os.dup(fd),'rb') as stream:raw=stream.read(limit+1)
        after=os.fstat(fd)
        require(len(raw)<=limit and (before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==
            (after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns))
        if system_python:require(sha(raw)==PYTHON_SHA)
        return raw
    finally:os.close(fd)


def readpin(path,expected,limit=2*1024*1024):
    raw=regular(path,limit);require(sha(raw)==pin(expected));return raw


def syncdir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)


def newdir(path):
    require(path.parent.resolve()==path.parent and not path.is_symlink())
    path.mkdir(mode=0o700);syncdir(path.parent)


def newfile(path,raw):
    require(path.parent.resolve()==path.parent)
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    syncdir(path.parent)


def save(value):
    tmp=JOURNAL.with_name('operation.json.pending');newfile(tmp,canonical(value)+b'\n')
    os.replace(tmp,JOURNAL);syncdir(DOMAIN)


def stamp(value):
    require(type(value) is str and len(value)<=80)
    dt=datetime.fromisoformat(value.replace('Z','+00:00'))
    require(dt.tzinfo is not None and dt.utcoffset().total_seconds()==0)
    return dt.timestamp()


def configuration(expected):
    raw=readpin(CONFIG,expected);cfg=parsed(raw)
    require(type(cfg) is dict and set(cfg)=={'format','operation_id','run_id','case_id','controller_sha256',
        'recorder_sha256','postprocess_runner_sha256','bootstrap_manifest_sha256','external_review_sha256'})
    require(cfg['format']=='linux-document-control-input/1' and cfg['operation_id']==OPERATION)
    require(cfg['run_id']==RUN_ID and cfg['case_id']==CASE_ID)
    for key in cfg:
        if key.endswith('_sha256'):pin(cfg[key])
    require(cfg['recorder_sha256']==RECORDER_SHA and sys.flags.isolated and sys.flags.dont_write_bytecode
        and sys.flags.no_site and Path(__file__).resolve()==CONTROL
        and Path(pwd.getpwuid(os.getuid()).pw_dir)==HOME)
    readpin(CONTROL,cfg['controller_sha256']);readpin(RUNNER,cfg['postprocess_runner_sha256'])
    readpin(DOMAIN/'control-review.json',cfg['external_review_sha256'])
    regular(PYTHON,100*1024*1024,True)
    require(Path(DOCKER).is_symlink() and os.readlink(DOCKER)==str(DOCKER_TARGET))
    readpin(DOCKER_TARGET,DOCKER_SHA,100*1024*1024)
    socket=(HOME/'.docker/run/docker.sock').stat()
    require(stat.S_ISSOCK(socket.st_mode) and socket.st_uid==os.getuid())
    for directory in (DOMAIN,PRODUCT,T,LOGS,DOMAIN/'cli-home',DOMAIN/'docker-config'):
        require(directory.resolve()==directory and directory.is_dir() and not directory.is_symlink())
    require(not list((DOMAIN/'cli-home').iterdir()) and
        set(p.name for p in (DOMAIN/'docker-config').iterdir())=={'config.json'}
        and regular(DOMAIN/'docker-config/config.json',16)==b'{}\n')
    return cfg


def snapshot():
    result={};total=0
    for directory,dirs,names in os.walk(T,followlinks=False):
        root=Path(directory);require(root.resolve()==root and not root.is_symlink())
        require(len(dirs)+len(names)<=256)
        for child in dirs:require(not (root/child).is_symlink())
        for name in names:
            path=root/name;raw=regular(path,32*1024*1024);total+=len(raw)
            require(total<=96*1024*1024 and len(result)<256)
            result[path.relative_to(T).as_posix()]=sha(raw)
    return result


def history(expected):
    if JOURNAL.exists():
        journal=parsed(regular(JOURNAL,4*1024*1024))
        require(journal['format']=='linux-document-orchestration/1' and journal['operation_id']==OPERATION
            and journal['configuration_sha256']==expected)
        return journal
    require(not JOURNAL.with_name('operation.json.pending').exists())
    return dict(format='linux-document-orchestration/1',operation_id=OPERATION,configuration_sha256=expected,
        phases={},calls=[],created_at=utc(),unknown=False)


def preserved(journal):
    current=snapshot()
    for phase in journal['phases'].values():
        if phase.get('state')=='complete':
            require(all(current.get(name)==expected for name,expected in phase['snapshot_after'].items()))
    return current


def window(cfg,journal,phase,phase_pin):
    # Bootstrap is a bounded prior builder. Once prepare exists it cannot recur.
    if phase=='bootstrap':
        require(not journal['phases'] and phase_pin==cfg['bootstrap_manifest_sha256'])
        return None
    if phase=='retire':return None  # Only compensation below, never a new case.
    original=parsed(regular(T/'preparation.json'))
    require(original['run_id']==cfg['run_id'] and original['case_id']==cfg['case_id']
        and original['recorder_sha256']==RECORDER_SHA and original['controller_sha256']==cfg['controller_sha256'])
    created,expires=stamp(original['created_at']),stamp(original['expires_at'])
    require(created<=time.time()<expires and 0<expires-created<=900)
    if phase=='prepare':require(sha(regular(T/'preparation.json'))==phase_pin)
    else:
        require(journal['phases']['prepare']['input_sha256']==sha(regular(T/'preparation.json')))
        require(journal['phases']['prepare']['expires_at']==original['expires_at'])
    if phase=='record':
        final=parsed(readpin(T/'final-registration.json',phase_pin))
        require(final['run_id']==cfg['run_id'] and final['case_id']==cfg['case_id']
            and created<=stamp(final['created_at'])<=time.time()<stamp(final['expires_at'])<=expires)
        expires=min(expires,stamp(final['expires_at']))
    return expires


def call(journal,phase,argv,*,timeout,grace=5,absolute=None):
    """Fixed child only. A stopped CLI is never daemon rollback evidence."""
    require(not STOP[0] or phase=='retire')
    deadline=time.monotonic()+timeout
    if absolute is not None:
        require(time.time()<absolute)
        deadline=min(deadline,time.monotonic()+absolute-time.time())
    index=len(journal['calls']);require(index<48)
    row=dict(index=index,phase=phase,argv=argv,state='intent',created_at=utc(),pid=None)
    journal['calls'].append(row);save(journal)
    proc=None;out=bytearray();err=bytearray();eof={'stdout':False,'stderr':False}
    code=None;error=None;signalled=False
    try:
        require(time.monotonic()<deadline and (absolute is None or time.time()<absolute)
            and (not STOP[0] or phase=='retire'))
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            env=dict(HOME=str(DOMAIN/'cli-home'),PATH='/usr/bin:/bin:/usr/sbin:/sbin',LANG='C'),
            close_fds=True,start_new_session=True)
        row['pid']=proc.pid;save(journal)
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout,selectors.EVENT_READ,('stdout',out))
            selector.register(proc.stderr,selectors.EVENT_READ,('stderr',err))
            while selector.get_map():
                if time.monotonic()>=deadline or (absolute is not None and time.time()>=absolute) or (STOP[0] and phase!='retire'):
                    raise TimeoutError('original child deadline or cancellation')
                for key,_ in selector.select(.1):
                    name,buffer=key.data;chunk=os.read(key.fileobj.fileno(),65536)
                    if not chunk:eof[name]=True;selector.unregister(key.fileobj)
                    else:
                        room=16*1024*1024-len(out)-len(err);buffer.extend(chunk[:max(0,room)])
                        require(len(chunk)<=room)
            code=proc.wait(timeout=max(.001,deadline-time.monotonic()))
            require(time.monotonic()<deadline and (absolute is None or time.time()<absolute) and all(eof.values()))
    except BaseException as caught:error=type(caught).__name__
    finally:
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate();signalled=True
                    try:proc.wait(timeout=grace)
                    except subprocess.TimeoutExpired:error=error or 'OriginalChildStillRunning'
                if code is None:code=proc.poll()
                row['child_exited']=proc.poll() is not None
            except BaseException as caught:error=error or type(caught).__name__;row['child_exited']=False
            for stream in (proc.stdout,proc.stderr):
                try:stream.close()
                except BaseException as caught:error=error or type(caught).__name__
        else:row['child_exited']=None
        # Do not SIGKILL a recorder/helper supervisor and mistake released locks
        # for stopped containers. Unknown remains and forbids subsequent work.
        for name,raw in [('stdout',out),('stderr',err)]:
            newfile(LOGS/('%02d.%s'%(index,name)),bytes(raw))
            row[name+'_sha256']=sha(raw);row[name+'_size']=len(raw);row[name+'_eof']=eof[name]
        row.update(state='unknown' if error else 'returned',exit_code=code,error_type=error,
            terminate_sent=signalled,finished_at=utc())
        if error:journal['unknown']=True
        save(journal)
    require(error is None and row['child_exited'] is True)
    return code,bytes(out),bytes(err)


def publish_helper(journal,phase,pin_value,expiry):
    stage=DOMAIN/'stages'/phase/'stage-manifest.json';manifest=parsed(readpin(stage,pin_value))
    require(manifest['phase']==phase and manifest['run_id']==RUN_ID and manifest['logical_base']==str(PRODUCT))
    timeout=180 if expiry is None else min(180,max(0,expiry-time.time()))
    require(timeout>0)
    code,raw,err=call(journal,phase,[PYTHON,'-I','-B','-S',str(RUNNER),phase,pin_value],timeout=timeout,grace=90,absolute=expiry)
    require(code==0 and err==b'')
    result=parsed(raw)
    require(result['format']=='linux-quality-postprocess/1' and result['phase']==phase and result['state']=='complete'
        and result['manifest_sha256']==pin_value
        and result['input_hashes_unchanged'] is True and result['outer_cleanup_confirmed'] is True
        and result['execution_admitted'] is False and type(result['artifacts']) is dict
        and set(result['artifacts'])==OUTPUTS[phase])
    expected_routing=([dict(original=str(T/name),actual='/output/collection/'+name)
        for name in ('aggregation-intent.json','evidence.json')] if phase=='aggregate' else [])
    require(result['collector_write_routing']==expected_routing)
    if expiry is not None:require(time.time()<expiry)
    outputs={}
    for name,item in result['artifacts'].items():
        require(type(item) is dict and set(item)=={'sha256','size','base64'})
        data=base64.b64decode(item['base64'],validate=True)
        require(type(item['size']) is int and len(data)==item['size']<=4*1024*1024 and sha(data)==pin(item['sha256']))
        require(not (T/name).exists() and not (T/name).is_symlink());outputs[name]=data
    # All paths are fixed here, not derived from candidate artifact names.
    for name,data in outputs.items():
        destination=T/name
        if not destination.parent.exists():newdir(destination.parent)
        newfile(destination,data)
    return dict(output_sha256={name:sha(raw) for name,raw in outputs.items()},
        collector_write_routing=result.get('collector_write_routing'))


def recorder(journal,phase,pin_value,expiry):
    readpin(RECORDER,RECORDER_SHA);readpin(T/'recorder.py',RECORDER_SHA)
    require(expiry is not None and time.time()<expiry)
    # The child itself checks fresh-before-start and clips every ordinary CLI
    # to the original window. Grace is exclusively for original stop/cleanup.
    code,out,err=call(journal,phase,[PYTHON,'-I','-B','-S',str(RECORDER),phase,pin_value],
        timeout=max(.001,expiry-time.time()),grace=180,absolute=expiry)
    require(code==0 and err==b'')
    value=parsed(out)
    require(value['phase']==phase and value['state']=='recorded' and value['execution_admitted'] is False
        and value['engineering_accepted'] is False)
    path=T/'preparation/manifest.json' if phase=='prepare' else T/'records'/journal['case_id']/'terminal.json'
    record=parsed(regular(path))
    require(value['result_sha256']==sha(canonical(record)))
    if phase=='record':
        op=parsed(regular(T/'record-operation.json'))
        require(op['state']=='complete' and op['pending_effect'] is None
            and record['operation_sha256']==sha(regular(T/'record-operation.json')))
    return dict(result_sha256=sha(regular(path)),result_relative=path.relative_to(T).as_posix())


def docker(journal,args,allowed=(0,)):
    argv=[DOCKER,'--host','unix://'+str(HOME/'.docker/run/docker.sock'),
        '--config',str(DOMAIN/'docker-config'),*args]
    code,out,err=call(journal,'retire',argv,timeout=15)
    require(code in allowed);return code,out,err


def one(raw):
    value=parsed(raw);require(type(value) is list and len(value)==1 and type(value[0]) is dict);return value[0]


def retire(journal,manifest_pin):
    """Known successful preparation only; unknown creation needs reconciliation.

    Preserve every original product journal and raw receipt. Removal of retained
    seed/image does not turn a failed/unknown record into accepted work.
    """
    manifest=parsed(readpin(T/'preparation/manifest.json',manifest_pin))
    op=parsed(readpin(T/'preparation/operation.json',manifest['records']['operation.json']))
    require(op['state']=='complete' and op['pending_effect'] is None
        and op['operation_id']==journal['run_id']+':image' and op['run_id']==journal['run_id']
        and op['case_id']==journal['case_id'] and manifest['image_sha256']==op['image_sha256'])
    seed=pin(op['seed_id']);image='sha256:'+pin(op['image_sha256'])
    # A failed record without a known original CID is not safe to adopt by name.
    if 'record' in journal['phases']:
        original=parsed(regular(T/'record-operation.json'));cid=pin(original['cid'])
        code,out,err=docker(journal,['inspect',cid],allowed=(0,1))
        if code==0:
            value=one(out);labels=value['Config']['Labels']
            require(value['Id']==cid and value['Image']==image and labels.get('v4.run')==journal['run_id']
                and labels.get('v4.case')==journal['case_id'] and labels.get('v4.nonce')==original['nonce'])
            if value['State']['Running']:
                docker(journal,['stop','--time=2',cid]);_,raw,_=docker(journal,['inspect',cid]);value=one(raw)
                require(value['Id']==cid and value['Config']['Labels'].get('v4.nonce')==original['nonce'])
            require(value['State']['Running'] is False and value['State']['Pid']==0)
            docker(journal,['rm',cid]);code,out,err=docker(journal,['inspect',cid],allowed=(1,))
        require(container_absent(code,out,err,cid))
    _,raw,_=docker(journal,['inspect',seed]);value=one(raw);labels=value['Config']['Labels']
    require(value['Id']==seed and value['Image']==BASE_IMAGE and labels.get('v4.operation')==op['operation_id']
        and labels.get('v4.nonce')==op['nonce'] and labels.get('v4.payload')==op['image_payload_sha256']
        and value['Name']=='/v4-linux-document-input-'+op['registration_sha256'][:24]
        and value['State']['Status']=='created' and value['State']['Running'] is False
        and value['State']['Pid']==0 and value['State']['StartedAt']=='0001-01-01T00:00:00Z')
    docker(journal,['rm',seed]);code,out,err=docker(journal,['inspect',seed],allowed=(1,))
    require(container_absent(code,out,err,seed))
    _,raw,_=docker(journal,['image','inspect',image]);value=one(raw)
    original=one(readpin(T/'preparation/derived-image.json',manifest['records']['derived-image.json']))
    require(value['Id']==original['Id']==image and value['Config']==original['Config'] and value['RootFS']==original['RootFS'])
    docker(journal,['image','rm',image]);code,out,err=docker(journal,['image','inspect',image],allowed=(1,))
    require(image_absent(code,out,err,image))
    return dict(seed_removed=seed,image_removed=image,original_record_reclassified=False)


def main():
    require(len(sys.argv)==4 and sys.argv[1] in PHASES)
    phase=sys.argv[1];config_pin=pin(sys.argv[2]);phase_pin=pin(sys.argv[3])
    cfg=configuration(config_pin)
    lock=os.open(DOMAIN/'control.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        info=os.fstat(lock);require(stat.S_ISREG(info.st_mode) and info.st_nlink==1)
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        journal=history(config_pin);journal.update(run_id=cfg['run_id'],case_id=cfg['case_id'])
        require(phase not in journal['phases'])
        if phase!='retire':
            require(not journal['unknown'] and not STOP[0] and 'retire' not in journal['phases'])
            prior=PHASES[:PHASES.index(phase)]
            require(all(journal['phases'].get(name,{}).get('state')=='complete' for name in prior))
        else:
            require(journal['phases'].get('prepare',{}).get('state')=='complete'
                and all(row.get('child_exited') is True for row in journal['calls']))
        before=preserved(journal);expiry=window(cfg,journal,phase,phase_pin)
        row=dict(state='intent',input_sha256=phase_pin,created_at=utc(),snapshot_before=before)
        if phase=='prepare':row['expires_at']=parsed(regular(T/'preparation.json'))['expires_at']
        journal['phases'][phase]=row;save(journal)
        try:
            if phase in OUTPUTS:result=publish_helper(journal,phase,phase_pin,expiry)
            elif phase in ('prepare','record'):result=recorder(journal,phase,phase_pin,expiry)
            else:result=retire(journal,phase_pin)
            after=snapshot();require(all(after.get(name)==value for name,value in before.items()))
            row.update(state='complete',result=result,snapshot_after=after,finished_at=utc());save(journal)
        except BaseException as error:
            row.update(state='unknown',error_type=type(error).__name__,finished_at=utc());journal['unknown']=True
            save(journal);raise
        print(json.dumps(dict(format='linux-document-orchestration-result/1',operation_id=OPERATION,phase=phase,
            state='complete',journal_sha256=sha(regular(JOURNAL,4*1024*1024)),execution_admitted=False,
            engineering_accepted=False,unknown_preserved=journal['unknown'])),flush=True)
    finally:os.close(lock)


if __name__=='__main__':
    def stopping(signum,frame):STOP[0]=True
    signal.signal(signal.SIGTERM,stopping);signal.signal(signal.SIGINT,stopping)
    try:main()
    except BaseException as error:
        print(json.dumps(dict(format='linux-document-orchestration-result/1',state='blocked',
            error_type=type(error).__name__,execution_admitted=False)),file=sys.stderr)
        raise SystemExit(2)
