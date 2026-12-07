"""Pure fixed-path data packaging. Never imports candidates or starts a process.

Externally reviewed current T snapshot and phase inputs are required. Output is
only runtime/staged/<phase>; no original T or installed DOMAIN file is written.
An incomplete output directory is retained and cannot be reused by this script.
"""
from pathlib import Path
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
import re
import stat
import sys

ROOT=Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence')
BASE=ROOT/'linux-prepare-case-admission-20261207/runtime'
DOMAIN=ROOT/'linux-quality-recorder-domain-20261207'
PRODUCT=ROOT/'linux-quality-recorder-20261207'
T=PRODUCT/'T'
STATIC_PIN='371a48f53e255fce8a2d22eda1b41272027945f840fe078dfe3920cea3b645f3'
PHASES=('handoff','aggregate','gate')
MAX_FILE=32*1024*1024
MAX_TOTAL=96*1024*1024

def require(value):
    if not value: raise ValueError('fixed stage packaging rejected')

def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()

def parse(raw):
    def pairs(rows):
        result={}
        for key,value in rows:
            require(key not in result);result[key]=value
        return result
    def bad(value):raise ValueError('nonfinite JSON')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)

def read(path,maximum=MAX_FILE):
    require(path.resolve()==path and not any(p.is_symlink() for p in (path,*path.parents)))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid() and before.st_size<=maximum)
        with os.fdopen(os.dup(fd),'rb') as stream:raw=stream.read(maximum+1)
        after=os.fstat(fd)
        require(len(raw)<=maximum and (before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns))
        return raw
    finally:os.close(fd)

def sync(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)

def new(path,raw):
    require(path.parent.resolve()==path.parent)
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    sync(path.parent)

def snapshot():
    result={};total=0
    require(T.is_dir() and T.resolve()==T)
    for directory,dirs,names in os.walk(T,followlinks=False):
        parent=Path(directory);require(parent.resolve()==parent and len(dirs)+len(names)<=256)
        require(all(not (parent/name).is_symlink() for name in dirs))
        for name in names:
            path=parent/name;require(not name.endswith('.pending'))
            raw=read(path);total+=len(raw);require(total<=MAX_TOTAL and len(result)<256)
            result[path.relative_to(T).as_posix()]=raw
    return result

def hashes(raws):return {name:sha(raw) for name,raw in raws.items()}

def main():
    require(Path(__file__).resolve()==BASE/'freeze-stage.py' and len(sys.argv)==3 and sys.argv[1] in PHASES
        and re.fullmatch('[0-9a-f]{64}',sys.argv[2]) and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode)
    phase,request_pin=sys.argv[1:]
    raw=read(BASE/'STATIC-STAGE-INPUTS.json');require(sha(raw)==STATIC_PIN);fixed=parse(raw)
    request_raw=read(BASE/'freeze-requests'/ (phase+'.json'));require(sha(request_raw)==request_pin);request=parse(request_raw)
    require(set(request)=={'format','phase','static_inputs_sha256','current_operation_sha256','T_snapshot','reviewed',
        'plan_sha256','trust_sha256','python_sha256','python_version','phase_review_sha256','original_expires_at'})
    require(request['format']=='linux-quality-stage-freeze/1' and request['phase']==phase and request['static_inputs_sha256']==STATIC_PIN)
    require(request['python_sha256']==fixed['python_sha256'] and request['python_version']==fixed['python_version'])
    review_raw=read(BASE/'phase-reviews'/(phase+'.json'));require(sha(review_raw)==request['phase_review_sha256']);review=parse(review_raw)
    require(review.get('decision')=='GO_FIXED_STAGE_PACKAGING_ONCE' and review.get('reviewer')=='/root/independent_issue15'
        and review.get('phase')==phase and review.get('static_inputs_sha256')==STATIC_PIN
        and review.get('script_sha256')==sha(read(Path(__file__)))
        and review.get('T_snapshot')==request['T_snapshot']
        and review.get('current_operation_sha256')==request['current_operation_sha256'])
    out=BASE/'staged'/phase
    require(not out.exists() and not out.is_symlink())
    lock=os.open(DOMAIN/'control.lock',os.O_RDONLY|os.O_NOFOLLOW)
    try:
        info=os.fstat(lock);require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==os.getuid())
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        opraw=read(DOMAIN/'operation.json');require(sha(opraw)==request['current_operation_sha256']);op=parse(opraw)
        require(op['unknown'] is False and op['run_id']==fixed['run_id'] and phase not in op['phases'] and 'retire' not in op['phases'])
        previous={'handoff':'prepare','aggregate':'record','gate':'aggregate'}[phase]
        require(op['phases'][previous]['state']=='complete' and op['phases']['bootstrap']['state']=='complete')
        for path,pin in fixed['original_files'].items():
            if path!=str(DOMAIN/'operation.json'):require(sha(read(Path(path)))==pin)
        current=snapshot();require(hashes(current)==request['T_snapshot'])
        for name,row in fixed['original_outputs'].items():require(sha(current[name])==row['sha256'])
        preparation=parse(current['preparation.json'])
        require(preparation['expires_at']==request['original_expires_at'])
        expiry=datetime.fromisoformat(preparation['expires_at'].replace('Z','+00:00'))
        created=datetime.fromisoformat(preparation['created_at'].replace('Z','+00:00'))
        require(created.tzinfo is not None and expiry.tzinfo is not None and 0<(expiry-created).total_seconds()<=900
            and created<=datetime.now(timezone.utc)<expiry)
        forbidden={'handoff':{'plan.json','trust.json','aggregation-intent.json','evidence.json'},
                   'aggregate':{'aggregation-intent.json','evidence.json'},'gate':set()}[phase]
        require(not forbidden.intersection(current))
        if phase=='handoff':
            require(request['plan_sha256'] is None and request['trust_sha256'] is None)
            pins=request['reviewed'];names={'binding_sha256':'subject/delivery-binding.json','capsule_sha256':'capsule.json',
                'oracle_sha256':'oracle.json','collector_sha256':'collector.py','domain_sha256':'domain.json',
                'controller_sha256':'controller.py','recorder_sha256':'recorder.py','review_sha256':'review.json'}
            require(type(pins) is dict and set(pins)==set(names))
            for key,name in names.items():require(pins[key]==sha(current[name]))
            for name in ('domain.json','capsule.json','oracle.json'):require(canonical(parse(current[name]))==current[name])
        else:
            require(request['reviewed'] is None and request['plan_sha256']==sha(current['plan.json']) and request['trust_sha256']==sha(current['trust.json']))
        collected={}
        for name,row in fixed['files'].items():
            require(name.startswith('/input/') and '..' not in Path(name).parts)
            content=read(BASE/'static/payload'/name[1:]);require(sha(content)==row['sha256'] and len(content)==row['size']);collected[name]=content
        collected.update({str(T/name):content for name,content in current.items()})
        require(len(collected)<=512 and sum(map(len,collected.values()))<=MAX_TOTAL)
        manifest=dict(format='linux-quality-postprocess-stage/1',phase=phase,run_id=fixed['run_id'],logical_base=str(PRODUCT),
            product_commit=fixed['product_commit'],files={n:dict(sha256=sha(b),size=len(b)) for n,b in collected.items()},
            reviewed=request['reviewed'],plan_sha256=request['plan_sha256'],trust_sha256=request['trust_sha256'],
            python_sha256=request['python_sha256'],python_version=request['python_version'])
        rawmanifest=canonical(manifest);require(len(rawmanifest)<=256*1024)
        parent=BASE/'staged'
        if not parent.exists():parent.mkdir();sync(BASE)
        require(parent.resolve()==parent);out.mkdir();sync(parent)
        new(out/'packaging-intent.json',canonical(dict(format='fixed-stage-packaging-intent/1',phase=phase,request_sha256=request_pin,
            review_sha256=request['phase_review_sha256'],original_operation_sha256=sha(opraw),static_sha256=STATIC_PIN)))
        for absolute,content in collected.items():
            dest=out/'payload'/absolute[1:];dest.parent.mkdir(parents=True,exist_ok=True);new(dest,content)
        # Persist every newly created directory edge before completion, not just
        # each leaf file; a partial tree without completion remains unusable.
        for directory,dirs,names in os.walk(out,topdown=False):sync(Path(directory))
        sync(parent)
        require(snapshot()==current and read(DOMAIN/'operation.json')==opraw and read(BASE/'freeze-requests'/(phase+'.json'))==request_raw
            and read(BASE/'phase-reviews'/(phase+'.json'))==review_raw and datetime.now(timezone.utc)<expiry)
        new(out/'stage-manifest.json',rawmanifest)
        # Intent and receipt stay outside the payload. Only payload+stage manifest
        # may be copied to the original unused DOMAIN stage after final review.
        new(out/'packaging-complete.json',canonical(dict(format='fixed-stage-packaging-complete/1',phase=phase,
            request_sha256=request_pin,stage_manifest_sha256=sha(rawmanifest),input_files=len(collected),
            input_bytes=sum(map(len,collected.values())),execution_admitted=False)))
    finally:os.close(lock)
    print(json.dumps(dict(format='fixed-stage-packaging-result/1',phase=phase,stage_manifest_sha256=sha(rawmanifest),
        candidate_imports=0,subprocesses=0,active_writes=0,execution_admitted=False)))

if __name__=='__main__':main()
