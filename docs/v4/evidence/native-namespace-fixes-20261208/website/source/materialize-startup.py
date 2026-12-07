"""Fixed original three-request producer; SOURCE, not a readiness observer.

Only original installed Store facts and explicitly supplied current resource
observation are consumed. No Store.change/provider call/new principal/ID, quota
inference, approval or task grant. Partial provenance cannot be regenerated.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time
from datetime import datetime,timezone
BASE=Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-20261207')
CONTROL=BASE/'control'
SETUP_SHA='f28b4869c1be5e2cc91a4a1350f289d77ea66cc7c45252eab967c3750dbc2413'
SEQUENCE_SHA='2db0ddc6baef201c91f87cd167d1a7dbaab65fff69b72cdf361299b5adef350b'
CALLER_SHA='36f902eeab4369f0106ea7baa72fd5893d486b1b36c785c77b69f4d7df5dcd02'
ENTRY_SHA='daa730171e63fa3a5851ae04a9aa339f04d146549b4168d6c158fce823405d02'
ACTIONS=('register-initial-budget','register-worker','enable-lifecycle')
IDS=tuple('native-first-delivery-20261207:'+s for s in ('initial-budget','register-worker','enable-lifecycle'))
HASH=re.compile(r'[0-9a-f]{64}\Z')
OUTPUTS=('resource-observation.json','startup-requests.json')

def require(v):
    if not v:raise ValueError('fixed original startup input reconciliation required')
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp(s):return datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()
def fresh(source):require(stamp(source['observed_at'])<=time.time()<stamp(source['expires_at']))

def compose(setup,installed,state,sequence,source):
    """Pure fixed projection, not evidence generation or policy approval."""
    require(type(state['revision']) is int and state['revision']>=0 and state['operations']=={}
        and installed['store_id']==state['store_id'] and installed['project_id']==setup['project_id']=='ubuntu-expense-summary'
        and state['snapshot']['project']['id']==setup['project_id'] and state['snapshot']['project']['owner_principals']==[setup['actor']]
        and setup['actor']=='owner-oowanghuan' and sequence['actor']==setup['actor'] and sequence['setup_sha256']==SETUP_SHA)
    require(type(source) is dict and set(source)=={'format','observed_at','expires_at','worker_state','worker_quota','authenticated','authorized','evidence_refs'}
        and source['format']=='native-website-resource-source/1' and source['worker_state'] in ('available','offline','paused')
        and source['worker_quota'] in ('available','exhausted','unknown') and type(source['authenticated']) is bool
        and type(source['authorized']) is bool and 0<stamp(source['expires_at'])-stamp(source['observed_at'])<=300
        and type(source['evidence_refs']) is list and 0<len(source['evidence_refs'])<=16
        and len(set(source['evidence_refs']))==len(source['evidence_refs'])
        and all(type(v) is str and 0<len(v)<=1024 and '\0' not in v for v in source['evidence_refs']))
    rows=copy.deepcopy(sequence['operations'])
    require(len(rows)==3 and tuple(r['action'] for r in rows)==ACTIONS and tuple(r['operation_id'] for r in rows)==IDS
        and all(type(r['revision_offset']) is int and r['revision_offset']==i for i,r in enumerate(rows)))
    registration=rows[1]['payload'];lifecycle=rows[2]['payload']
    registration['worker'].update(state=source['worker_state'],quota=source['worker_quota'])
    lifecycle['workers'][0].update(authenticated=source['authenticated'],authorized=source['authorized'])
    rows[0]['payload'].update(store_id=state['store_id'],project_id=setup['project_id'])
    for row in rows:row['expected_revision']=state['revision']+row.pop('revision_offset')
    observation=dict(format='native-startup-resource-observation/1',store_id=state['store_id'],
        registration_sha256=sha(canonical(registration)),lifecycle_sha256=sha(canonical(lifecycle)),
        observed_at=source['observed_at'],expires_at=source['expires_at'],evidence_refs=list(source['evidence_refs']))
    requests=dict(format='native-startup-requests/1',setup_sha256=SETUP_SHA,installation_sha256=sha(canonical(installed)),
        store_id=state['store_id'],project_id=setup['project_id'],actor=setup['actor'],
        resource_observation_sha256=sha(canonical(observation)),requests=rows)
    return canonical(observation),canonical(requests)

def persist(control,read,save,observation_raw,requests_raw,intent,check):
    """Exclusive provenance only; reads historical complete output, never repairs."""
    ip=control/'startup-materialization-intent.json';rp=control/'startup-materialization-result.json'
    expected=dict(format='native-startup-materialized/1',intent_sha256=sha(canonical(intent)),
        output_sha256={OUTPUTS[0]:sha(observation_raw),OUTPUTS[1]:sha(requests_raw)},store_written=False)
    if os.path.lexists(ip):
        require(read(ip)==canonical(intent) and read(rp)==canonical(expected))
        require(read(control/OUTPUTS[0])==observation_raw and read(control/OUTPUTS[1])==requests_raw)
        return expected
    require(not os.path.lexists(rp) and all(not os.path.lexists(control/n) for n in OUTPUTS))
    check();save(ip,canonical(intent));check()
    save(control/OUTPUTS[0],observation_raw);check()
    save(control/OUTPUTS[1],requests_raw);check()
    save(rp,canonical(expected));return expected

def main(pin):
    require(type(pin) is str and HASH.fullmatch(pin) and sys.platform=='linux' and os.getuid()==os.geteuid()==1000
        and sys.version_info[:2]==(3,14) and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode)
    # Fixed helper loader uses nofollow stdlib I/O before importing any candidate.
    import stat
    def initial_read(path):
        for parent in (path.parent,*path.parent.parents):
            s=parent.lstat();require(stat.S_ISDIR(s.st_mode) and s.st_uid in (0,1000) and not s.st_mode&0o022)
        fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            s=os.fstat(fd);require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid in (0,1000) and not s.st_mode&0o022 and s.st_size<=65536)
            with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(65537)
            identity=lambda v:(v.st_dev,v.st_ino,v.st_uid,v.st_mode,v.st_nlink,v.st_size,v.st_mtime_ns,v.st_ctime_ns)
            require(len(raw)==s.st_size and identity(s)==identity(os.fstat(fd))==identity(path.lstat()));return raw
        finally:os.close(fd)
    def load(name,pin):
        path=CONTROL/name;require(sha(initial_read(path))==pin)
        spec=importlib.util.spec_from_file_location('fixed_'+name.replace('-','_'),path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        require(sha(initial_read(path))==pin);return module
    caller=load('initialize-product-r2.py',CALLER_SHA);entry=load('website-entry-r2.py',ENTRY_SHA)
    require(sha(entry.fixed_python())==caller.PYTHON_SHA)
    entry.frozen_tree(entry.SOURCE,caller.SOURCE_SHA,'website-source-pins-r2.json',('framework','scripts','schemas','templates','apps'))
    roots=('attr','attrs','jsonschema','jsonschema_specifications','referencing','rpds','typing_extensions.py',
        'attrs-25.4.0.dist-info','jsonschema-4.19.2.dist-info','jsonschema_specifications-2023.12.1.dist-info',
        'referencing-0.36.2.dist-info','rpds_py-0.27.1.dist-info','typing_extensions-4.15.0.dist-info')
    entry.frozen_tree(entry.DEPS,caller.DEPENDENCIES_SHA,'website-dependency-pins.json',roots)
    setup_raw=entry.read(CONTROL/'setup.json',65536);sequence_raw=entry.read(CONTROL/'request-sequence.json',65536)
    source_raw=entry.read(CONTROL/'resource-source-observation.json',65536)
    require(sha(setup_raw)==SETUP_SHA and sha(sequence_raw)==SEQUENCE_SHA and sha(source_raw)==pin)
    setup,sequence,source=map(entry.parse,(setup_raw,sequence_raw,source_raw))
    sys.path[:0]=[str(entry.DEPS),str(entry.SOURCE)]
    from framework.lite import native_install,native_startup
    from framework.local.store import Store
    with native_install._locked() as (folder,guard):
        original,plan,initial=native_install._prepared(folder,setup_raw,SETUP_SHA)
        require(os.path.lexists(folder/'installed.json'))
        installed=native_install._committed(folder,original,plan,SETUP_SHA)
        inspected=Store(BASE/'project').inspect();require(not inspected['consistency_errors'] and inspected['state']==initial)
        observation_raw,requests_raw=compose(setup,installed,initial,sequence,source)
        # Reuse actual API input validation rather than another Store/schema.
        native_startup.inputs(requests_raw,sha(requests_raw),observation_raw,sha(observation_raw),setup,SETUP_SHA,installed)
        intent=dict(format='native-startup-materialization-intent/1',setup_sha256=SETUP_SHA,sequence_sha256=SEQUENCE_SHA,
            source_sha256=pin,installed_sha256=sha(canonical(installed)),initial_state_sha256=sha(canonical(initial)))
        def check():
            fresh(source);guard();current=Store(BASE/'project').inspect()
            require(not current['consistency_errors'] and current['state']==initial
                and entry.read(CONTROL/'setup.json',65536)==setup_raw
                and entry.read(CONTROL/'request-sequence.json',65536)==sequence_raw
                and entry.read(CONTROL/'resource-source-observation.json',65536)==source_raw)
        result=persist(CONTROL,lambda p:entry.read(p,65536),native_install._save,observation_raw,requests_raw,intent,check)
    print(canonical(result).decode());return 0
if __name__=='__main__':
    try:require(len(sys.argv)==2);raise SystemExit(main(sys.argv[1]))
    except Exception as error:
        print(json.dumps(dict(format='native-startup-materialized/1',state='unknown',error_type=type(error).__name__,store_written=False)));raise SystemExit(2)
