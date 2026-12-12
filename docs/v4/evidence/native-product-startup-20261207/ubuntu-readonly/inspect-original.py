"""Fixed read-only metadata observation, NOT launch/recovery/admission.

No framework imports, shell, subprocess, credentials, recursive discovery,
locks, writes or process/cgroup operations. Absence does not establish an unused
task: the authoritative Store and actual process liveness are NOT inspected.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

BASE = Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-20261207')
DOMAIN = ('domain-intent','domain-created','limits-intent','limits-observed','fork-intent',
          'join-intent','joined','release-intent','stop-intent','empty-observed','remove-intent','removed',
          'external-stop-intent','external-empty-observed','external-remove-intent','external-stop-result')
INV = re.compile(r'(inv-[0-9a-f]{64})\.(json|stdin|stdout|stderr|stdout\.partial|stderr\.partial)\Z')
HASH = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z')
LIMITS = {'control':65536,'reservations':1048576,'domain':65536,'invocations':1048576}
TERMINAL = {'exited','stopped','timed_out','output_limited','outcome_unknown'}
MAX_ENTRIES = 32
MAX_TOTAL = 8*1048576


def digest(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def require(value):
    if not value:raise ValueError('fixed original metadata unavailable')


def parsed(raw):
    def pairs(items):
        out={}
        for key,value in items:
            require(key not in out);out[key]=value
        return out
    def invalid(_):raise ValueError('nonfinite metadata')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)


def signature(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_uid,st.st_size,st.st_mtime_ns,st.st_ctime_ns)


def directory(path):
    require(path.is_absolute() and '..' not in path.parts)
    fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        for part in path.parts[1:]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            os.close(fd);fd=child
        return fd
    except BaseException:
        os.close(fd);raise


def names(fd):
    found=[]
    scan_fd=os.open('.',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
    try:
        with os.scandir(scan_fd) as rows:
            for row in rows:
                found.append(row.name)
                require(len(found)<=MAX_ENTRIES)
    finally:os.close(scan_fd)
    return sorted(found)


def read(fd,name,limit):
    before=os.stat(name,dir_fd=fd,follow_symlinks=False)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=limit)
    # A replacement FIFO must not block before fstat can reject the race.
    child=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=fd)
    try:
        require(signature(before)==signature(os.fstat(child)))
        raw=bytearray()
        while len(raw)<=limit:
            part=os.read(child,min(65536,limit+1-len(raw)))
            if not part:break
            raw.extend(part)
        require(len(raw)<=limit and signature(before)==signature(os.fstat(child))
                and signature(before)==signature(os.stat(name,dir_fd=fd,follow_symlinks=False)))
        return bytes(raw),before
    finally:os.close(child)


def allowed(folder,name):
    if folder=='control':return name in ('launch.json','launch-review.json')
    if folder=='reservations':return name=='launches.json'
    if folder=='domain':return name in {n+'.json' for n in DOMAIN}
    return bool(INV.fullmatch(name))


def ignored(folder,name):
    # Names only; no lock acquisition or executable contents read.
    return (folder=='control' and name=='native_cgroup.py') or (folder=='reservations' and name=='launch.lock') or (folder=='invocations' and name=='invocation.lock')


def snapshot():
    result={'base_present':False,'files':{},'directories':{},'errors':[], 'raw':{}}
    handles={};initial={};total=0
    try:
        try:base=directory(BASE)
        except FileNotFoundError:return result
        handles['']=base;result['base_present']=True
        initial['']=(signature(os.fstat(base)),names(base))
        if set(initial[''][1])-{'control','invocations','reservations','domain'}:
            result['errors'].append('unexpected_base_entries')
        for folder in ('control','invocations','reservations','domain'):
            try:fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=base)
            except FileNotFoundError:
                result['directories'][folder]={'present':False};continue
            handles[folder]=fd;before=signature(os.fstat(fd));listed=names(fd);initial[folder]=(before,listed)
            result['directories'][folder]={'present':True,'device':before[0],'inode':before[1],'entries':len(listed)}
            for name in listed:
                if ignored(folder,name):continue
                if not allowed(folder,name):
                    result['errors'].append('unexpected_'+folder+'_entry');continue
                raw,info=read(fd,name,LIMITS[folder]);total+=len(raw);require(total<=MAX_TOTAL)
                relative=folder+'/'+name
                result['raw'][relative]=raw
                result['files'][relative]={'sha256':digest(raw),'size':len(raw),'device':info.st_dev,
                    'inode':info.st_ino,'uid':info.st_uid,'mode':stat.S_IMODE(info.st_mode)}
        # No lock/write: mutation while observing makes this snapshot unknown.
        for folder,(sig,listed) in initial.items():
            require(signature(os.fstat(handles[folder]))==sig and names(handles[folder])==listed)
        for relative,original in result['raw'].items():
            folder,name=relative.split('/');again,info=read(handles[folder],name,LIMITS[folder])
            require(again==original and info.st_ino==result['files'][relative]['inode'])
        current=directory(BASE)
        try:require(signature(os.fstat(current))==initial[''][0])
        finally:os.close(current)
    except (OSError,ValueError,UnicodeError,TypeError) as error:
        result['errors'].append('read_'+type(error).__name__)
    finally:
        for fd in handles.values():
            try:os.close(fd)
            except OSError:result['errors'].append('close_OSError')
    return result


def classify(observed,at):
    raw=observed['raw'];errors=list(observed['errors'])
    report=dict(format='v4-native-original-inspection/1',observed_at=at.isoformat(),
        base_present=observed['base_present'],directories=observed['directories'],files=observed['files'],
        classification='unknown',errors=errors,authorization_clock='unobserved',recorded_state=None,
        original_invocation_id=None,recorded_exit_code=None,recorded_pid=None,
        configuration_binding_verified=False,metadata_links_consistent=False,
        domain_terminal_files_present=False,store_inspected=False,process_liveness_inspected=False,
        unused_verified=False,writer_stop_confirmed=False,execution_admitted=False,
        ordinary_effects_performed=False)
    if errors:return report
    if not raw:
        report['classification']='absent_unverified';return report
    try:
        for name,value in raw.items():
            if name.startswith('domain/') and name.endswith('.json'):
                require(type(parsed(value)) is dict)
        config=parsed(raw['control/launch.json']) if 'control/launch.json' in raw else None
        if config is not None:
            require(type(config) is dict and config.get('format')=='native-cgroup-launch/1')
            require(type(config.get('operation_id')) is str and ID.fullmatch(config['operation_id']))
            stamp=config.get('expires_at');require(type(stamp) is str and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z',stamp))
            expiry=datetime.fromisoformat(stamp[:-1]+'+00:00')
            report['authorization_clock']='expired' if at>=expiry else 'not_expired'
            report['original_operation_id']=config['operation_id'];report['expires_at']=stamp
            if 'control/launch-review.json' in raw:
                require(digest(raw['control/launch-review.json'])==config.get('review_sha256'))
        ids={INV.fullmatch(name.split('/',1)[1])[1] for name in raw if name.startswith('invocations/')}
        reservation=parsed(raw['reservations/launches.json']) if 'reservations/launches.json' in raw else None
        intents=[]
        if reservation is not None:
            require(type(reservation) is dict and set(reservation)=={'format','intents'} and reservation['format']=='launch-reservations/1')
            intents=reservation['intents'];require(type(intents) is list and len(intents)<=MAX_ENTRIES)
            for row in intents:
                require(type(row) is dict and type(row.get('invocation_id')) is str and re.fullmatch(r'inv-[0-9a-f]{64}',row['invocation_id']))
                ids.add(row['invocation_id'])
        if len(ids)>1:
            report['classification']='conflict';return report
        if not ids:
            report['classification']='partial' if config is None or any(k.startswith('domain/') for k in raw) else 'expired' if report['authorization_clock']=='expired' else 'configured_unverified'
            return report
        inv=next(iter(ids));report['original_invocation_id']=inv
        if 'invocations/'+inv+'.json' not in raw:
            report['classification']='unknown' if intents else 'partial';return report
        record=parsed(raw['invocations/'+inv+'.json'])
        require(type(record) is dict and record.get('format')=='provider-invocation/1' and record.get('invocation_id')==inv)
        state=record.get('state');require(type(state) is str and state in TERMINAL|{'launch_intent','running'})
        report['recorded_state']=state
        if type(record.get('exit_code')) is int:report['recorded_exit_code']=record['exit_code']
        if type(record.get('pid')) is int and record['pid']>0:report['recorded_pid']=record['pid']
        partial=record.get('native_partial_capture') is not None or any(n.endswith('.partial') for n in raw)
        if state=='outcome_unknown' or partial:
            report['classification']='unknown';return report
        if config is None or 'control/launch-review.json' not in raw or len(intents)!=1:
            report['classification']='partial';return report
        binding=record.get('binding_sha256');intent=record.get('intent_sha256')
        require(type(binding) is str and HASH.fullmatch(binding) and type(intent) is str and HASH.fullmatch(intent))
        require(inv=='inv-'+digest(canonical({'operation_id':config['operation_id'],'binding':binding})))
        row=intents[0]
        for key in ('authority','binding_sha256','intent_sha256','selection'):
            require(canonical(row.get(key))==canonical(record.get(key)))
        require(row.get('state')=='launch_reserved' and row.get('cwd')==config.get('workspace')
            and row.get('journal_root')==str(BASE/'invocations') and canonical(config.get('authority'))==canonical(record.get('authority'))
            and record.get('work_package_id')==config.get('work_package_id') and record.get('baseline_sha')==config.get('baseline_sha')
            and record.get('stdin_sha256')==config.get('prompt_sha256'))
        report['metadata_links_consistent']=True
        if state in ('launch_intent','running'):
            report['classification']='recorded_active';return report
        complete=True
        for stream in ('stdin','stdout','stderr'):
            key='invocations/'+inv+'.'+stream
            if key not in raw:complete=False;continue
            require(digest(raw[key])==record.get(stream+'_sha256'))
        if 'domain/domain-intent.json' in raw:
            domain=parsed(raw['domain/domain-intent.json']);reg=domain.get('registration') if type(domain) is dict else None
            require(type(reg) is dict and reg.get('invocation_id')==inv and reg.get('binding_sha256')==binding
                and reg.get('intent_sha256')==intent and canonical(reg.get('authority'))==canonical(record.get('authority')))
        domain_complete=all('domain/'+n+'.json' in raw for n in DOMAIN[:12])
        report['domain_terminal_files_present']=domain_complete
        if 'domain/external-stop-intent.json' in raw:
            # Even complete external-stop files cannot supply original child wait.
            report['classification']='unknown';return report
        if not complete or not domain_complete:report['classification']='partial'
        elif report['authorization_clock']=='expired':report['classification']='expired'
        else:report['classification']='terminal_observed_unverified'
    except (ValueError,KeyError,TypeError,UnicodeError,OverflowError) as error:
        report['errors'].append('metadata_'+type(error).__name__);report['classification']='unknown'
    return report


def main():
    if len(sys.argv)!=1:raise ValueError('no path, PID or command arguments accepted')
    report=classify(snapshot(),datetime.now(timezone.utc))
    data=canonical(report);require(len(data)<=65536)
    print(data.decode(),flush=True)
    return 0 if not report['errors'] else 2


if __name__=='__main__':raise SystemExit(main())
