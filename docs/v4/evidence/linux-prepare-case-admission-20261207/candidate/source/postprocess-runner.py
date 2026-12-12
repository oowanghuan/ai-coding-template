"""SOURCE only: exact four-phase offline helper controller, never host imports.

Derived from the reviewed fixed isolated test controller; new bytes require
independent domain review. A stage pin selects already frozen original inputs,
not arbitrary paths or execution approval. Never-started seed packaging only;
readonly, nonroot, no network/host mounts/ports and owned bounded cleanup.
"""
from pathlib import Path
import base64
import hashlib
import io
import json
import os
import pwd
import re
import selectors
import signal
import stat
import subprocess
import sys
import tarfile
import time
import uuid
from datetime import datetime, timezone

ACCOUNT_HOME = Path(pwd.getpwuid(os.getuid()).pw_dir)
BASE = ACCOUNT_HOME / '.codex/v4-project-lead/wp303-evidence/linux-quality-recorder-domain-20261207'
LOGICAL = '<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence/linux-quality-recorder-20261207'
PHASES = ('bootstrap','handoff','aggregate','gate')
INPUT = None
PIN = None
PHASE = None
IMAGE = 'sha256:c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4'
BASE_LAYERS = ['sha256:9a354992483c962fa69075527e7a2690fd9103f53d2c10af083fb31f24335256', 'sha256:4aff305cca15d79431846eb83b1b8b9a5b33f4e84bd0be540fd5354d984562cd', 'sha256:b1a98b49c3c5e9cb6691107911ae403a9474ac804572abc91d3d20e5b6e961a9', 'sha256:faf6422597f2274f88b687bd7f735de7361d44be3f1b55e3151826f7ef4ca105', 'sha256:76fd4ec9d33d54dda2a1e0b76a7b01ea75c15344e734b17825e17bbbd27f43a7', 'sha256:86fd9cfb17fac5cc8f535b4559491e54cf5cc973894357164fb9155f58f9c41f', 'sha256:de78c07a7b96c4981a5bbc6034c012964bf0bfa6ce1ea45ec8dc53c1907c9f65']
BASE_CONFIG = {'Cmd': ['/bin/bash'], 'Env': ['PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'LANG=C.UTF-8', 'LC_ALL=C.UTF-8', 'PLAYWRIGHT_BROWSERS_PATH=/ms-playwright'], 'Labels': {'org.opencontainers.image.version': '24.04'}}
DOCKER = '/usr/local/bin/docker'
DOCKER_SHA = 'd47e67dc2187c8e9ea2bf9cb83f1fd4b7cfce95a34acaf9c31b6c38328b1efc9'
SOCKET = ACCOUNT_HOME / '.docker/run/docker.sock'
ENV = dict(PATH='/usr/bin:/bin', HOME='/tmp/home', TMPDIR='/tmp', LANG='C.UTF-8',
           LC_ALL='C.UTF-8', HOSTNAME='v4-quality-postprocess', PLAYWRIGHT_BROWSERS_PATH='/ms-playwright',
           PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')


def sha(data): return hashlib.sha256(data).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()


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


def read_fixed(path,limit):
    if path.resolve()!=path or any(p.is_symlink() for p in (path,*path.parents)):raise ValueError('linked source')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>limit:raise ValueError('bounded regular input required')
        with os.fdopen(os.dup(fd),'rb') as stream:data=stream.read(limit+1)
        after=os.fstat(fd)
        if len(data)>limit or (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns):raise ValueError('input changed during read')
        return data
    finally:os.close(fd)


def strict_json(data):
    def pairs(rows):
        value={}
        for k,v in rows:
            if k in value:raise ValueError('duplicate JSON key')
            value[k]=v
        return value
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(data,object_pairs_hook=pairs,parse_constant=bad)


def frozen():
    if INPUT.is_symlink() or INPUT.resolve()!=INPUT:raise ValueError('linked input root')
    raw=read_fixed(INPUT.parent/'stage-manifest.json',256*1024)
    if len(raw)>256*1024 or sha(raw)!=PIN:raise ValueError('stage manifest pin differs')
    manifest=strict_json(raw)
    if (set(manifest)!={'format','phase','run_id','logical_base','product_commit','files','reviewed',
        'plan_sha256','trust_sha256','python_sha256','python_version'}
        or manifest['format']!='linux-quality-postprocess-stage/1' or manifest['phase']!=PHASE
        or manifest['logical_base']!=LOGICAL):raise ValueError('fixed stage contract')
    files=manifest['files']
    if not isinstance(files,dict) or not 1<=len(files)<=512:raise ValueError('bounded input set')
    expected=set();total=0
    for absolute,row in files.items():
        path=Path(absolute)
        if (not path.is_absolute() or str(path)!=absolute or '..' in path.parts
            or not (absolute.startswith('/input/') or absolute.startswith(LOGICAL+'/T/'))
            or absolute=='/input/stage-manifest.json' or set(row)!={'sha256','size'}
            or not re.fullmatch('[0-9a-f]{64}',row['sha256'])):raise ValueError('input outside fixed projection')
        relative=absolute[1:];expected.add(relative);source=INPUT/relative
        if source.resolve()!=source or any(p.is_symlink() for p in (source,*source.parents)):raise ValueError('linked input')
        st=source.stat()
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>32*1024*1024:raise ValueError('input shape')
        data=read_fixed(source,32*1024*1024);total+=len(data)
        if len(data)!=row['size'] or sha(data)!=row['sha256'] or total>96*1024*1024:raise ValueError('input drift/limit')
    paths=list(INPUT.rglob('*'))
    if any(p.is_symlink() or not (p.is_file() or p.is_dir()) for p in paths):raise ValueError('unsafe input tree')
    if {p.relative_to(INPUT).as_posix() for p in paths if p.is_file()}!=expected:raise ValueError('unexpected payload')
    return manifest


def main():
    global INPUT,PIN,PHASE
    if len(sys.argv)!=3 or sys.argv[1] not in PHASES or not re.fullmatch('[0-9a-f]{64}',sys.argv[2]):raise ValueError('fixed phase and external pin required')
    if Path(__file__).resolve()!=BASE/'postprocess-runner.py':raise ValueError('outside controller path')
    PHASE,PIN=sys.argv[1:];role=PHASE;INPUT=BASE/'stages'/PHASE/'payload';manifest=frozen()
    config = BASE / 'docker-config'; home = BASE / 'cli-home'
    si = SOCKET.stat()
    if (not stat.S_ISSOCK(si.st_mode) or si.st_uid != os.geteuid()
            or sha(Path(DOCKER).read_bytes()) != DOCKER_SHA
            or config.is_symlink() or home.is_symlink()
            or set(p.name for p in config.iterdir()) != {'config.json'}
            or (config/'config.json').is_symlink() or (config/'config.json').read_bytes() != b'{}\n'
            or list(home.iterdir())): raise ValueError('controller dependency/config drift')
    run = BASE / (role + '-run'); run.mkdir(mode=0o700, exist_ok=False)
    name = 'v4-quality-postprocess-20261207-' + role
    seed_name = name + '-input'
    nonce = uuid.uuid4().hex
    env = dict(HOME=str(home), PATH='/usr/bin:/bin:/usr/sbin:/sbin', LANG='C')
    journal = dict(format='linux-quality-postprocess-runtime/1', role=role, started_at=now(),
        controller_sha256=sha(Path(__file__).read_bytes()), image=IMAGE, manifest_sha256=PIN,
        inputs=manifest, state='intent', steps=[], cid=None, seed_cid=None, derived_image=None,
        ownership_nonce=nonce, processing_complete=False,
        cleanup_confirmed=False, stopped_observed=False, candidate_host_imported=False)
    cid = seed = derived = base_image = None
    interrupted = False
    cleaning = False
    normal_deadline=time.monotonic()+180
    cleanup_deadline=None
    result=None

    def stop_requested(signum, frame):
        nonlocal interrupted
        interrupted = True

    signal.signal(signal.SIGTERM, stop_requested)
    signal.signal(signal.SIGINT, stop_requested)

    def save():
        t = run/'journal.tmp'
        with os.fdopen(os.open(t,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'w') as f:
            json.dump(journal,f,ensure_ascii=False,indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(t,run/'journal.json')
        fd=os.open(run,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:os.fsync(fd)
        finally:os.close(fd)

    def call(args, timeout=15, input_path=None):
        if interrupted and not cleaning: raise InterruptedError('stop requested before next effect')
        if time.monotonic()>=(cleanup_deadline if cleaning else normal_deadline):raise TimeoutError('fixed phase deadline before next operation')
        if input_path is not None and input_path != run/'inputs.tar': raise ValueError('fixed archive stdin only')
        step = dict(index=len(journal['steps']), argv=[DOCKER,'--host','unix://'+str(SOCKET),
            '--config',str(config)]+args, state='intent',at=now())
        journal['steps'].append(step); save()
        out,err=bytearray(),bytearray(); proc=None; code=None; source=None
        try:
            source=input_path.open('rb') if input_path else None
            deadline=min(time.monotonic()+timeout,cleanup_deadline if cleaning else normal_deadline)
            if time.monotonic()>=deadline:raise TimeoutError('original phase deadline before Popen')
            proc=subprocess.Popen(step['argv'],stdin=source if source else subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
            with selectors.DefaultSelector() as sel:
                sel.register(proc.stdout,selectors.EVENT_READ,out);sel.register(proc.stderr,selectors.EVENT_READ,err)
                while sel.get_map():
                    if interrupted and not cleaning: raise InterruptedError('stop requested; retain original operation')
                    if time.monotonic()>deadline: raise TimeoutError('original Docker operation outcome requires reconciliation')
                    for key,_ in sel.select(min(.2,max(0,deadline-time.monotonic()))):
                        chunk=os.read(key.fileobj.fileno(),16384)
                        if not chunk: sel.unregister(key.fileobj)
                        else:
                            key.data.extend(chunk)
                            if len(out)+len(err)>16*1024*1024: raise ValueError('bounded Docker output exceeded')
                remaining=deadline-time.monotonic()
                if remaining<=0:raise TimeoutError('original deadline at EOF')
                code=proc.wait(timeout=remaining)
                if time.monotonic()>=deadline:raise TimeoutError('original deadline after wait')
            step.update(state='returned',exit_code=code)
        except BaseException as exc:
            code=None
            step.update(state='unknown_or_failed',exit_code=None,error_type=type(exc).__name__)
        finally:
            if source is not None: source.close()
            if proc is not None:
                step['client_cleanup_errors']=[]
                try:
                    if proc.poll() is None: proc.kill()
                except BaseException as exc: step['client_cleanup_errors'].append(type(exc).__name__)
                try: proc.wait(timeout=5)
                except BaseException as exc: step['client_cleanup_errors'].append(type(exc).__name__)
                for f in (proc.stdout,proc.stderr):
                    try: f.close()
                    except BaseException as exc: step['client_cleanup_errors'].append(type(exc).__name__)
                if step['client_cleanup_errors']: code=None
            for suffix,data in [('stdout',out),('stderr',err)]:
                with (run/('%02d.%s.log'%(step['index'],suffix))).open('xb') as f:
                    f.write(data);f.flush();os.fsync(f.fileno())
                step[suffix+'_sha256']=sha(data)
            save()
        return code,bytes(out)

    def inspect(identifier, image=False):
        code,raw=call((['image','inspect'] if image else ['inspect'])+[identifier])
        if code!=0: raise ValueError('original container observation unavailable')
        values=json.loads(raw)
        if len(values)!=1: raise ValueError('ambiguous original container')
        return values[0]

    def owned(v, seed_object=False):
        n=seed_name if seed_object else name
        return (v['Name']=='/'+n and v['Image']==(IMAGE if seed_object else derived) and
                v['Config']['Labels'].get('v4.operation')==n and
                v['Config']['Labels'].get('v4.setup.nonce')==nonce and
                re.fullmatch('[0-9a-f]{64}',v['Id']) is not None)

    def normalized_config(config):
        return {k:v for k,v in config.items() if v not in (None,'',[],{})}

    def derived_ok(v):
        config=dict(base_image['Config']);config['Labels']=dict(config.get('Labels') or {},**{'v4.operation':seed_name,'v4.setup.nonce':nonce,'desktop.docker.io/ports.scheme':'v2'})
        return (v['Id']!=IMAGE and v['Os']==base_image['Os'] and v['Architecture']==base_image['Architecture']
            and v['RootFS']['Type']=='layers' and len(v['RootFS']['Layers'])==len(base_image['RootFS']['Layers'])+1
            and v['RootFS']['Layers'][:-1]==base_image['RootFS']['Layers']
            and normalized_config(v['Config'])==normalized_config(config))

    def seed_boundary(v):
        h=v['HostConfig']
        if (not owned(v,True) or v['State']['Running'] or v['State']['Restarting'] or v['State']['Status']!='created'
            or v['State']['Pid']!=0 or v['State']['StartedAt']!='0001-01-01T00:00:00Z'
            or h['Privileged'] or h['NetworkMode']!='none' or v['Mounts'] or h.get('Binds')
            or h.get('VolumesFrom') or v['Config'].get('Volumes') or h.get('PortBindings')
            or h.get('Devices') or h.get('DeviceRequests') or h['PidMode'] not in ('','private')
            or h['IpcMode'] not in ('','private') or h.get('CapAdd') or set(h['CapDrop'])!={'ALL'}):
            raise ValueError('seed must be original never-started object with no host access')

    def boundary(v):
        h=v['HostConfig'];c=v['Config']; expected=['-I','-B','/input/postprocess-harness.py',PHASE,PIN]
        if (not owned(v) or v['State']['Running'] or c['User']!='65534:65534'
            or c['Hostname']!='v4-quality-postprocess' or c['Entrypoint']!=['/usr/bin/python3'] or c['Cmd']!=expected
            or sorted(c['Env'])!=sorted(k+'='+val for k,val in ENV.items())
            or h['NetworkMode']!='none' or not h['ReadonlyRootfs'] or h['Privileged']
            or h['PidMode'] not in ('','private') or h['IpcMode'] not in ('','private')
            or h.get('CapAdd') or set(h['CapDrop'])!={'ALL'}
            or set(h['SecurityOpt']) not in ({'no-new-privileges:true'},{'no-new-privileges'})
            or h['PidsLimit']!=64 or h['Memory']!=536870912 or h['MemorySwap']!=536870912
            or h['NanoCpus']!=1000000000 or h['ShmSize']!=67108864
            or h.get('PortBindings') or h.get('Devices') or h.get('DeviceRequests')
            or h.get('Binds') or h.get('VolumesFrom') or c.get('Volumes') or v['Mounts']
            or h.get('Tmpfs')!={'/tmp':'rw,noexec,nosuid,nodev,size=128m,mode=1777','/output':'rw,noexec,nosuid,nodev,size=16m,mode=700,uid=65534,gid=65534'}
            or h['RestartPolicy']['Name']!='no'): raise ValueError('exact no-host-mount boundary differs; never start')

    save()
    try:
        # Deterministic regular-file archive; no host chmod or bind mount.
        # UID0 / modes are data packaging inside the new image, not host policy.
        archive_files={absolute[1:]:INPUT/absolute[1:] for absolute in manifest['files']}
        archive_files['input/stage-manifest.json']=INPUT.parent/'stage-manifest.json'
        dirs={'input',LOGICAL[1:]+'/C'}
        if PHASE!='bootstrap':dirs.add(LOGICAL[1:]+'/T')
        for key in archive_files:
            dirs.update(str(p) for p in Path(key).parents if str(p)!='.')
        for directory in list(dirs):dirs.update(str(p) for p in Path(directory).parents if str(p)!='.')
        with (run/'inputs.tar').open('xb') as stream:
            with tarfile.open(fileobj=stream,mode='w',format=tarfile.USTAR_FORMAT) as archive:
                for directory in sorted(dirs):
                    info=tarfile.TarInfo(directory);info.type=tarfile.DIRTYPE;info.mode=0o555;archive.addfile(info)
                for key,path in sorted(archive_files.items()):
                    data=path.read_bytes();expected=PIN if key=='input/stage-manifest.json' else manifest['files']['/'+key]['sha256']
                    if sha(data)!=expected:raise ValueError('input drift before archive')
                    info=tarfile.TarInfo(key);info.mode=0o444;info.size=len(data);archive.addfile(info,io.BytesIO(data))
            stream.flush();os.fsync(stream.fileno())
        journal['archive_sha256']=sha((run/'inputs.tar').read_bytes());save();frozen()
        base_image=inspect(IMAGE,True)
        if (base_image['Id']!=IMAGE or base_image['Os']!='linux' or base_image['Architecture']!='arm64'
            or base_image['RootFS']!={'Type':'layers','Layers':BASE_LAYERS}
            or normalized_config(base_image['Config'])!=BASE_CONFIG):
            raise ValueError('exact cached base missing')
        journal['seed_create_intent']=True;save()
        code,raw=call(['create','--name',seed_name,'--label','v4.operation='+seed_name,
            '--label','v4.setup.nonce='+nonce,'--pull=never','--network=none',
            '--cap-drop=ALL','--security-opt=no-new-privileges:true',IMAGE])
        if code!=0 or not re.fullmatch(b'[0-9a-f]{64}\n?',raw):
            journal['state']='seed_create_unknown_or_failed';raise ValueError('seed create not confirmed; never retry')
        seed=raw.decode().strip();journal['seed_cid']=seed;save();seed_boundary(inspect(seed))
        frozen();code,_=call(['cp','-',seed+':/'],input_path=run/'inputs.tar')
        if code!=0: raise ValueError('input copy unknown or failed; seed never starts')
        frozen();seed_boundary(inspect(seed));code,raw=call(['diff',seed])
        if code!=0: raise ValueError('seed diff unavailable')
        permitted={'/'+k for k in archive_files}|{'/'+d for d in dirs}
        lines=raw.decode().splitlines()
        if not lines or any(not line.startswith('A ') or line[2:] not in permitted for line in lines):
            raise ValueError('seed changed outside fixed added input paths')
        journal['seed_diff']=lines;save()
        code,raw=call(['commit',seed],timeout=30)
        if code!=0 or not re.fullmatch(b'sha256:[0-9a-f]{64}\n?',raw):
            journal['state']='commit_unknown_or_failed';raise ValueError('derived image unknown; never retry')
        derived=raw.decode().strip();journal['derived_image']=derived;save()
        if not derived_ok(inspect(derived,True)): raise ValueError('derived exact base/config/layers differ')
        seed_boundary(inspect(seed));journal['seed_never_started_observed']=True;save()
        command=['create','--name',name,'--label','v4.operation='+name,'--pull=never',
            '--label','v4.setup.nonce='+nonce,
            '--network=none','--read-only','--user','65534:65534','--cap-drop=ALL',
            '--security-opt=no-new-privileges:true','--pids-limit=64','--memory=512m',
            '--memory-swap=512m','--cpus=1','--shm-size=64m',
            '--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777',
            '--tmpfs','/output:rw,noexec,nosuid,nodev,size=16m,mode=700,uid=65534,gid=65534',
            '--hostname','v4-quality-postprocess','--workdir','/tmp','--entrypoint','/usr/bin/python3']
        for key,val in ENV.items(): command+=['--env',key+'='+val]
        command += [derived,'-I','-B','/input/postprocess-harness.py',PHASE,PIN]
        journal['test_create_intent']=True;save();code,raw=call(command)
        if code!=0 or not re.fullmatch(b'[0-9a-f]{64}\n?',raw):
            journal['state']='create_unknown_or_failed';raise ValueError('create not confirmed; never retry')
        cid=raw.decode().strip();journal['cid']=cid;save();boundary(inspect(cid))
        frozen();boundary(inspect(cid));journal['boundary_inspect_passed']=True;save()
        code,raw=call(['start','--attach',cid],timeout=180);journal['container_attach_exit_code']=code
        # Preserve valid unknown/partial helper output even when attach fails.
        try:
            parsed=[strict_json(line) for line in raw.decode().splitlines() if line.startswith('{')]
            if len(parsed)==1 and parsed[0].get('format')=='linux-quality-postprocess/1':result=parsed[0]
        except (ValueError,UnicodeError):pass
        observed=inspect(cid);journal['exit_observation']=observed['State']
        if code!=0 or observed['State']['Running'] or observed['State']['ExitCode']!=0:
            raise ValueError('postprocess failed or incomplete')
        rows=[json.loads(line) for line in raw.decode().splitlines() if line.startswith('{')]
        if len(rows)!=1:raise ValueError('single bounded helper result required')
        result=rows[0]
        if (result.get('format')!='linux-quality-postprocess/1' or result.get('phase')!=PHASE
            or result.get('state')!='complete' or result.get('input_hashes_unchanged') is not True
            or result.get('manifest_sha256')!=PIN
            or any(result.get(k) is not False for k in ('execution_admitted','recorder_execution','real_checker_execution','engineering_accepted'))):
            raise ValueError('helper incomplete; no result adoption')
        expected={
            'bootstrap':{'capsule.json','oracle.json','runtime-input.json','source-provenance.json','subject/artifact.txt','subject/check.py','subject/delivery-binding.json',
                         'git-records/commit.raw','git-records/tree.raw','git-records/commands.json','git-records/tree-command.json'},
            'handoff':{'plan.json'},'aggregate':{'aggregation-intent.json','evidence.json'},'gate':{'gate-report.json'}}[PHASE]
        if set(result['artifacts'])!=expected:raise ValueError('unexpected helper outputs')
        outputdir=run/'artifacts';outputdir.mkdir();total=0
        for key,row in result['artifacts'].items():
            if set(row)!={'sha256','size','base64'}:raise ValueError('artifact contract')
            data=base64.b64decode(row['base64'],validate=True);total+=len(data)
            if total>8*1024*1024 or len(data)!=row['size'] or sha(data)!=row['sha256']:raise ValueError('output bytes mismatch')
            path=outputdir/key;path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
        frozen();journal.update(state='processing_observed',processing_complete=True,receipt=result,inputs_unchanged=True)
    except BaseException as exc:
        journal.update(error_type=type(exc).__name__,error=str(exc))
        if journal['state']=='intent': journal['state']='failed'
    finally:
        cleaning=True;cleanup_deadline=min(normal_deadline+60,time.monotonic()+60);journal['cleanup']={}
        for identity,fallback,is_seed in [(cid,name,False),(seed,seed_name,True)]:
            try:
                if not journal.get('seed_create_intent' if is_seed else 'test_create_intent'):
                    journal['cleanup'][fallback]=dict(not_created=True,removed=True,stopped=True);continue
                value=inspect(identity if identity is not None else fallback)
                if not owned(value,is_seed): raise ValueError('cleanup original nonce ownership mismatch')
                original=value['Id']
                if value['State']['Running']:
                    call(['stop','--time=2',original],timeout=10);value=inspect(original)
                stopped=not value['State']['Running'] and not value['State']['Restarting']
                if not stopped: raise ValueError('original container still running')
                code,_=call(['rm',original])
                if code!=0:raise ValueError('original remove unconfirmed')
                absent,out=call(['inspect',original]);last=journal['steps'][-1]
                err=(run/('%02d.stderr.log'%last['index'])).read_bytes()
                missing=container_absent(absent,out,err,original)
                journal['cleanup'][fallback]=dict(cid=original,stopped=stopped,removed=missing,absence_observed=missing)
            except BaseException as exc:
                journal['cleanup'][fallback]=dict(removed=False,error_type=type(exc).__name__)
        try:
            if not all(journal['cleanup'][n].get('removed') is True for n in (name,seed_name)):
                raise ValueError('retain derived image while any original container cleanup unresolved')
            if derived is None:
                code,raw=call(['image','ls','--no-trunc','--quiet','--filter','label=v4.setup.nonce='+nonce])
                ids=raw.decode().splitlines()
                if code!=0 or len(ids)!=1: raise ValueError('unknown derived image requires original reconciliation')
                derived=ids[0]
            if not derived_ok(inspect(derived,True)): raise ValueError('refuse removing unowned derived image')
            code,_=call(['image','rm',derived])
            if code!=0:raise ValueError('original derived image remove unconfirmed')
            absent,out=call(['image','inspect',derived]);last=journal['steps'][-1]
            err=(run/('%02d.stderr.log'%last['index'])).read_bytes()
            missing=image_absent(absent,out,err,derived)
            journal['cleanup']['derived_image']=dict(image=derived,removed=missing,absence_observed=missing)
        except BaseException as exc:
            journal['cleanup']['derived_image']=dict(removed=False,error_type=type(exc).__name__)
        journal['cleanup_confirmed']=len(journal['cleanup'])==3 and all(r.get('removed') is True for r in journal['cleanup'].values())
        journal['stopped_observed']=all(journal['cleanup'][n].get('stopped') is True for n in (name,seed_name))
        journal['finished_at']=now();save()
    if result is None:result=dict(format='linux-quality-postprocess/1',phase=PHASE,state='unknown',manifest_sha256=PIN,artifacts={},input_hashes_unchanged=False,execution_admitted=False)
    result['outer_cleanup_confirmed']=journal['cleanup_confirmed']
    if not journal['processing_complete'] or not journal['cleanup_confirmed']:result['state']='unknown'
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0 if journal['processing_complete'] and journal['cleanup_confirmed'] else 2


if __name__=='__main__': raise SystemExit(main())
