"""Prepared only: fixed offline bootstrap/handoff/aggregation/Gate subprocess.

Never import on the credentialed host. The reviewed outer controller admits the
exact image/input domain before this file is invoked. Manifest pins preserve
correspondence, not review authenticity. No checker or recorder execution here.
Aggregation routes ONLY its two save_new calls to a separate output filesystem;
this deliberately changes persistence destinations, never reads or plan paths.
Gate executes in a later fresh read-only image containing those original bytes.
"""
import base64
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

BASE = Path('/Users/huan/.codex/v4-project-lead/wp303-evidence/linux-quality-recorder-20261207')
T = BASE/'T'
C = BASE/'C'
INPUT = Path('/input')
OUTPUT = Path('/output')
SOURCE = INPUT/'source'
SITE = Path('/usr/local/lib/python3.12/dist-packages')
IMAGE = 'c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4'
PHASES = ('bootstrap','handoff','aggregate','gate')
HASH = re.compile(r'[0-9a-f]{64}\Z')
MODULES = {'framework.quality.collector':'framework/quality/collector.py',
 'framework.quality.linux_contract':'framework/quality/linux_contract.py',
 'framework.lite.linux_quality_handoff':'framework/lite/linux_quality_handoff.py',
 'framework.lite.linux_quality_capsule':'framework/lite/linux_quality_capsule.py',
 'framework.quality.linux_receipt_collector':'framework/quality/linux_receipt_collector.py',
 'framework.quality.gate':'framework/quality/gate.py'}
ENV = dict(PATH='/usr/bin:/bin',HOME='/tmp/home',TMPDIR='/tmp',LANG='C.UTF-8',LC_ALL='C.UTF-8',
 HOSTNAME='v4-quality-postprocess',PLAYWRIGHT_BROWSERS_PATH='/ms-playwright',
 PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
MAX_OUTPUT = 8*1024*1024


def require(value):
    if not value:raise ValueError('fixed postprocess contract rejected')


def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def parse(raw):
    def pairs(rows):
        result={}
        for k,v in rows:
            require(k not in result);result[k]=v
        return result
    def bad(_):raise ValueError('nonfinite JSON')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)


def read(path,limit=32*1024*1024,immutable=False):
    path=Path(path);require(path.is_absolute() and path.resolve()==path)
    require(not any(p.is_symlink() for p in (path,*path.parents)))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        first=os.fstat(fd)
        require(stat.S_ISREG(first.st_mode) and first.st_nlink==1 and first.st_size<=limit)
        if immutable:require(first.st_uid==0 and first.st_mode&0o222==0)
        with os.fdopen(os.dup(fd),'rb') as stream:raw=stream.read(limit+1)
        last=os.fstat(fd)
        require(len(raw)<=limit and (first.st_dev,first.st_ino,first.st_size,first.st_mtime_ns,first.st_ctime_ns)==
            (last.st_dev,last.st_ino,last.st_size,last.st_mtime_ns,last.st_ctime_ns))
        return raw
    finally:os.close(fd)


def descendants(root):
    require(root.resolve()==root and root.is_dir() and not root.is_symlink())
    found=set()
    for directory,dirs,files in os.walk(root,followlinks=False):
        require(len(dirs)+len(files)<=512 and len(found)<=512)
        for name in dirs:require(not (Path(directory)/name).is_symlink())
        for name in files:found.add(str(Path(directory)/name))
    require(len(found)<=512);return found


def input_snapshot(phase,pin):
    require(type(pin) is str and HASH.fullmatch(pin))
    raw=read(INPUT/'stage-manifest.json',256*1024,True);require(sha(raw)==pin)
    value=parse(raw)
    require(type(value) is dict and set(value)=={'format','phase','run_id','logical_base','product_commit',
        'files','reviewed','plan_sha256','trust_sha256','python_sha256','python_version'})
    require(value['format']=='linux-quality-postprocess-stage/1' and value['phase']==phase and phase in PHASES
        and value['logical_base']==str(BASE) and re.fullmatch('[0-9a-f]{40}',value['product_commit'])
        and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,63}',value['run_id']))
    files=value['files'];require(type(files) is dict and 1<=len(files)<=512)
    observed={};total=0
    for name,entry in files.items():
        path=Path(name);require(path.is_absolute() and '..' not in path.parts and str(path)==name
            and (INPUT in path.parents or T in path.parents) and path!=INPUT/'stage-manifest.json')
        require(type(entry) is dict and set(entry)=={'sha256','size'} and type(entry['size']) is int
            and 0<=entry['size']<=32*1024*1024 and HASH.fullmatch(entry['sha256']))
        data=read(path,32*1024*1024,True);total+=len(data)
        require(total<=96*1024*1024 and len(data)==entry['size'] and sha(data)==entry['sha256']);observed[name]=data
    actual=descendants(INPUT)-{str(INPUT/'stage-manifest.json')}
    if phase!='bootstrap':
        actual |= descendants(T)
        require(C.is_dir() and C.resolve()==C and not list(C.iterdir()))
    else:require(not T.exists())
    require(actual==set(files) and observed[str(INPUT/'postprocess-harness.py')]==read(Path(__file__).resolve(),immutable=True))
    for relative in MODULES.values():require(str(SOURCE/relative) in files)
    require(str(SOURCE/'schemas/evidence.schema.json') in files)
    if phase=='handoff':require(value['plan_sha256'] is None and value['trust_sha256'] is None and type(value['reviewed']) is dict)
    elif phase=='bootstrap':require(value['reviewed'] is None and value['plan_sha256'] is None and value['trust_sha256'] is None
        and value['python_sha256'] is None and value['python_version'] is None)
    else:require(value['reviewed'] is None and HASH.fullmatch(value['plan_sha256']) and HASH.fullmatch(value['trust_sha256']))
    if phase!='bootstrap':require(HASH.fullmatch(value['python_sha256']) and type(value['python_version']) is str)
    forbidden={'aggregation-intent.json','evidence.json'} if phase=='aggregate' else {'plan.json','trust.json','aggregation-intent.json','evidence.json'} if phase=='handoff' else set()
    require(all(str(T/name) not in files for name in forbidden))
    return value,observed


def runtime():
    require(sys.platform=='linux' and os.geteuid()==65534 and os.getpid()==1 and dict(os.environ)==ENV)
    status=Path('/proc/self/status').read_text(); require(re.search(r'^CapEff:\s+0+$',status,re.M)
        and re.search(r'^NoNewPrivs:\s+1$',status,re.M))
    require(sorted(p.name for p in Path('/proc').iterdir() if p.name.isdigit())==['1'])
    mounts=[]
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        left,right=line.split(' - ',1);a=left.split();b=right.split();mounts.append((a[4],a[5].split(','),b[0]))
    require(any(path=='/' and 'ro' in opts for path,opts,_ in mounts))
    require(any(path=='/output' and 'rw' in opts and kind=='tmpfs' for path,opts,kind in mounts))
    require(not any(path.startswith(str(BASE)) or path=='/input' for path,_,_ in mounts))
    require(not list(OUTPUT.iterdir()))
    # Complete Docker no-network/no-host-mount/resource checks belong to the
    # separately reviewed outside controller; this is only the inside subset.


def dependencies(observed):
    contract=parse(observed[str(INPUT/'dependency-contract.json')])
    require(contract['format']=='linux-quality-receipt-dependencies/1' and contract['image']=='sha256:'+IMAGE
        and contract['site_root']==str(SITE) and len(contract['sha256'])==118)
    for relative,pin in contract['sha256'].items():
        require(type(relative) is str and not relative.startswith('/') and all(x not in ('','..','.') for x in relative.split('/')))
        require(sha(read(SITE/relative,16*1024*1024))==pin)
    return contract


def module(name):
    loaded=importlib.import_module(name);expected=SOURCE/MODULES[name]
    require(Path(loaded.__file__).resolve()==expected)
    return loaded


def loaded_origins(snapshot,contract):
    """Only fixed source and the previously verified cached third-party bytes."""
    for loaded in list(sys.modules.values()):
        name=getattr(loaded,'__file__',None)
        if not name:continue
        path=Path(name).resolve()
        if SOURCE in path.parents:
            require(str(path) in snapshot and read(path,32*1024*1024,True)==snapshot[str(path)])
        elif SITE in path.parents:
            relative=str(path.relative_to(SITE));require(relative in contract['sha256']
                and sha(read(path,16*1024*1024))==contract['sha256'][relative])
        elif 'site-packages' in path.parts or 'dist-packages' in path.parts:
            raise ValueError('unexpected third-party origin')


def artifacts(raws):
    require(sum(len(v) for v in raws.values())<=MAX_OUTPUT)
    return {name:dict(sha256=sha(raw),size=len(raw),base64=base64.b64encode(raw).decode()) for name,raw in raws.items()}


def bootstrap(manifest):
    historical=INPUT/'historical'
    data=read(historical/'quality/subject/artifact.txt',65536)
    binding=parse(read(historical/'quality/subject/delivery-binding.json',65536))
    oracle=read(INPUT/'oracle.json',65536)
    provenance_raw=read(INPUT/'INPUT-PROVENANCE.json',65536);provenance=parse(provenance_raw)
    require(provenance['format']=='v4-historical-document-inputs/1' and provenance['current_store_freshness'] is False
        and provenance['grants_authority'] is False and provenance['engineering_accepted'] is False)
    expected={'historical/'+name for name in ('capture.json','oracle.json','capsule.json','authority.json',
        'authority.raw.json','requests.json','cli-export.json','quality/subject/delivery-binding.json','quality/subject/artifact.txt')}
    rows=provenance['originals'];require(type(rows) is list and len(rows)==9 and {r['path'] for r in rows}==expected)
    for row in rows:
        original=read(INPUT/row['path'],1024*1024)
        require(sha(original)==row['sha256'] and len(original)==row['bytes'])
    capture_raw=read(historical/'capture.json',65536);capture=parse(capture_raw)
    require(capture['format']=='lite-delivery-export/1' and capture['binding']==binding
        and capture['authority_sha256']==binding['authority_sha256']
        and base64.b64decode(capture['content_base64'],validate=True)==data
        and capture['provider_live'] is False and capture['engineering_accepted'] is False
        and capture['authority_written'] is False and binding['artifact_sha256']==sha(data))
    original_oracle=parse(read(historical/'oracle.json',65536))
    require(oracle==canonical(original_oracle) and sha(oracle)==provenance['oracle_projection']['sha256'])
    projected_provenance=canonical(dict(format='linux-capsule-historical-provenance/1',scope='historical-synthetic-fixture',
        current_authority=False,grants_authority=False,engineering_accepted=False,
        original_provenance_sha256=sha(provenance_raw),capture_sha256=sha(capture_raw),
        historical_capsule_sha256=sha(read(historical/'capsule.json',65536)),
        original_binding_sha256=sha(read(historical/'quality/subject/delivery-binding.json',65536)),
        oracle_sha256=sha(oracle)))
    work=OUTPUT/'bootstrap';work.mkdir();trusted=work/'trusted';trusted.mkdir();git=work/'git'
    builder=module('framework.lite.linux_quality_capsule')
    capsule=builder.make_linux_document_subject(trusted,git,dict(delivery_bytes=data,binding=binding,authority_sha256=binding['authority_sha256']))
    raw_commit=read(trusted/'capsule.commit',65536)
    tree=capsule['capsule']['subject']['tree']
    result=subprocess.run(['/usr/bin/git','-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false','cat-file','tree',tree],
        cwd=git,env=dict(PATH='/usr/bin:/bin',HOME=str(git),GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',GIT_TERMINAL_PROMPT='0'),
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
    require(result.returncode==0 and len(result.stdout)<=65536 and len(result.stderr)<=65536)
    python=Path('/usr/bin/python3').resolve();require(python==Path('/usr/bin/python3.12'))
    binary=read(python,24*1024*1024)
    runtime_input=dict(format='linux-document-base-runtime/1',base_image_sha256=IMAGE,
        python_sha256=sha(binary),python_version=sys.version)
    return {'capsule.json':canonical(capsule),'oracle.json':oracle,'runtime-input.json':canonical(runtime_input),
        'source-provenance.json':projected_provenance,
        **{'subject/'+p.name:read(p,65536) for p in (trusted/'subject').iterdir()},
        'git-records/commit.raw':raw_commit,'git-records/tree.raw':result.stdout,
        'git-records/commands.json':read(trusted/'git-commands.json',262144),
        'git-records/tree-command.json':canonical(dict(argv=result.args,exit_code=result.returncode,
            stdout_sha256=sha(result.stdout),stderr_sha256=sha(result.stderr),stderr_base64=base64.b64encode(result.stderr).decode()))},[]


def handoff(manifest):
    value=module('framework.lite.linux_quality_handoff').prepare_linux_recorder_plan(
        trusted_root=str(T),scratch_root=str(C),run_id=manifest['run_id'],
        capsule=parse(read(T/'capsule.json')),oracle=parse(read(T/'oracle.json')),domain=parse(read(T/'domain.json')),
        reviewed=manifest['reviewed'],python_version=manifest['python_version'])
    require(value['trusted_root']==str(T) and value['scratch_root']==str(C))
    return {'plan.json':canonical(value)},[]


class OutputRouter:
    """Only the two fixed collector writes; mark attempts before original I/O."""
    def __init__(self, original, target):
        require(target==OUTPUT/'collection')
        self.original=original;self.seen=[];self.failed=False
        self.allowed={T/'aggregation-intent.json':target/'aggregation-intent.json',T/'evidence.json':target/'evidence.json'}
    def __call__(self,path,value):
        path=Path(path);require(not self.failed and path in self.allowed and path not in self.seen)
        require(path==(T/'aggregation-intent.json' if not self.seen else T/'evidence.json'))
        self.seen.append(path)
        try:return self.original(self.allowed[path],value)
        except BaseException:
            self.failed=True;raise


def aggregate(manifest):
    collector=module('framework.quality.linux_receipt_collector');base=module('framework.quality.collector')
    require(collector.base is base and base.save_new.__module__==base.__name__
        and Path(base.save_new.__code__.co_filename).resolve()==SOURCE/MODULES[base.__name__])
    require(sha(read(T/'plan.json'))==manifest['plan_sha256'] and sha(read(T/'trust.json'))==manifest['trust_sha256'])
    target=OUTPUT/'collection';target.mkdir();original=base.save_new;router=OutputRouter(original,target)
    try:
        base.save_new=router
        collector.collect(T/'plan.json',manifest['plan_sha256'])
    finally:base.save_new=original
    require(router.seen==list(router.allowed) and set(p.name for p in target.iterdir())=={'aggregation-intent.json','evidence.json'})
    return {p.name:read(p,4*1024*1024) for p in target.iterdir()},[
        dict(original=str(path),actual=str(router.allowed[path])) for path in router.seen]



def gate(manifest):
    require(sha(read(T/'plan.json'))==manifest['plan_sha256'])
    value=module('framework.quality.gate').verify_bundle(T/'trust.json',manifest['trust_sha256'],manifest['run_id'])
    require(value['plan_sha256'] in (None,manifest['plan_sha256']))
    return {'gate-report.json':canonical(value)},[]


def main():
    require(len(sys.argv)==3 and sys.argv[1] in PHASES)
    phase,pin=sys.argv[1:];snapshot=None;raws={};routing=[]
    result=dict(format='linux-quality-postprocess/1',phase=phase,state='unknown',manifest_sha256=pin,
        input_hashes_unchanged=False,collector_write_routing=[],artifacts={},execution_admitted=False,
        recorder_execution=False,real_checker_execution=False,engineering_accepted=False)
    try:
        runtime();manifest,snapshot=input_snapshot(phase,pin);contract=dependencies(snapshot)
        if phase!='bootstrap':require(sha(read(Path('/usr/bin/python3').resolve(),24*1024*1024))==manifest['python_sha256']
            and sys.version==manifest['python_version'])
        sys.path.insert(0,str(SOURCE))
        raws,routing={'bootstrap':bootstrap,'handoff':handoff,'aggregate':aggregate,'gate':gate}[phase](manifest)
        loaded_origins(snapshot,contract)
        require(all(read(Path(path),32*1024*1024,True)==raw for path,raw in snapshot.items()))
        require(input_snapshot(phase,pin)[1]==snapshot)
        result.update(state='complete',input_hashes_unchanged=True)
    except BaseException as error:
        result['error_type']=type(error).__name__
        # Preserve a partial aggregation intent/output as unknown, never success.
        if phase=='aggregate' and (OUTPUT/'collection').is_dir():
            for name in ('aggregation-intent.json','evidence.json'):
                path=OUTPUT/'collection'/name
                if path.exists():raws[name]=read(path,4*1024*1024)
            routing=[dict(original=str(T/name),actual=str(OUTPUT/'collection'/name)) for name in raws]
    result.update(artifacts=artifacts(raws),collector_write_routing=routing,
        python_observation=dict(path='/usr/bin/python3.12',version=sys.version))
    print(json.dumps(result,sort_keys=True),flush=True)
    return 0 if result['state']=='complete' else 2


if __name__=='__main__':raise SystemExit(main())
