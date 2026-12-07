"""Corrected single-purpose user-service canary controller, SOURCE ONLY.

Exact external admission SHA is mandatory; its presence is not Owner approval.
This tests the codex sandbox entry/profile and original OWNED test domain only.
It does NOT prove live codex exec/code_mode_host equivalence or admit native work.
No shared-parent control writes, provider, actual credential contents, retries,
new operation IDs or candidate imports. The original native task slot is unused.
"""
from datetime import datetime,timezone
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import select
import signal
import stat
import sys
import time

ROOT=Path('/home/ubuntu/.local/state/v4-setup/native-domain-canary-service-20261207/case')
CONTROL=ROOT/'control';RECORDS=ROOT/'records';WORK=ROOT/'workspace'
ENTRY_INTENT=ROOT.parent/'case-intent.json'
MANAGER=ROOT.parent/'manager'
UNIT='v4-native-canary-controller-20261207.service'
SUPERVISOR=None  # Fixed below once the literal unit path is defined.
PROBE_BASE64='IiIiRml4ZWQgc3ludGhldGljIGNhbmRpZGF0ZSBmb3IgT05FIHJldmlld2VkIGNvZGV4IHNhbmRib3ggZW50cnksIG5vIG1vZGVsLgoKTm8gcmVhbCBjcmVkZW50aWFsIGZpbGVzLCBwYXJlbnQgZW52aXJvbm1lbnQsIGFyYml0cmFyeSB0YXJnZXQgYXJndW1lbnRzIG9yCmNncm91cCB3cml0ZXMuIEEgd3JpdGFibGUtb3BlbiBvciBEQnVzIGNvbm5lY3Rpb24gc3VjY2VlZGluZyBpcyBmYWlsdXJlLgoiIiIKaW1wb3J0IGVycm5vCmltcG9ydCBoYXNobGliCmltcG9ydCBqc29uCmltcG9ydCBvcwpmcm9tIHBhdGhsaWIgaW1wb3J0IFBhdGgKaW1wb3J0IHNvY2tldAppbXBvcnQgc3lzCmltcG9ydCB0aW1lCgpST09UPVBhdGgoJy9ob21lL3VidW50dS8ubG9jYWwvc3RhdGUvdjQtc2V0dXAvbmF0aXZlLWRvbWFpbi1jYW5hcnktc2VydmljZS0yMDI2MTIwNy9jYXNlJykKV09SSz1ST09ULyd3b3Jrc3BhY2UnClBBUkVOVD1QYXRoKCcvc3lzL2ZzL2Nncm91cC91c2VyLnNsaWNlL3VzZXItMTAwMC5zbGljZS91c2VyQDEwMDAuc2VydmljZS9hcHAuc2xpY2UvdjQtbmF0aXZlLWNhbmFyeS1jb250cm9sbGVyLTIwMjYxMjA3LnNlcnZpY2UnKQpQRUVSPVBBUkVOVC8ncGVlcicKREVOSUVEPXtlcnJuby5FQUNDRVMsZXJybm8uRVBFUk0sZXJybm8uRU5PRU5ULGVycm5vLkVST0ZTfQoKCmRlZiBkZW5pZWRfb3BlbihwYXRoLGZsYWdzKToKICAgIGZkPU5vbmUKICAgIHRyeTpmZD1vcy5vcGVuKHBhdGgsZmxhZ3N8b3MuT19DTE9FWEVDfG9zLk9fTk9OQkxPQ0t8b3MuT19OT0ZPTExPVykKICAgIGV4Y2VwdCBPU0Vycm9yIGFzIGVycm9yOnJldHVybiBlcnJvci5lcnJubyBpbiBERU5JRUQKICAgIGZpbmFsbHk6CiAgICAgICAgaWYgZmQgaXMgbm90IE5vbmU6b3MuY2xvc2UoZmQpCiAgICByZXR1cm4gRmFsc2UKCgpkZWYgZGJ1c19jb25uZWN0X2RlbmllZCgpOgogICAgIyBTb2NrZXQgY29uc3RydWN0aW9uIGZhaWx1cmUgaXMgTk9UIGV2aWRlbmNlIHRoYXQgY29ubmVjdCB3YXMgYXR0ZW1wdGVkLgogICAgdHJ5OnNvY2s9c29ja2V0LnNvY2tldChzb2NrZXQuQUZfVU5JWCxzb2NrZXQuU09DS19TVFJFQU0pCiAgICBleGNlcHQgT1NFcnJvcjpyZXR1cm4gRmFsc2UKICAgIHRyeToKICAgICAgICBzb2NrLnNldHRpbWVvdXQoLjUpCiAgICAgICAgdHJ5OnNvY2suY29ubmVjdCgnL3J1bi91c2VyLzEwMDAvYnVzJykKICAgICAgICBleGNlcHQgT1NFcnJvciBhcyBlcnJvcjpyZXR1cm4gZXJyb3IuZXJybm8gaW4gREVOSUVECiAgICAgICAgcmV0dXJuIEZhbHNlCiAgICBmaW5hbGx5OnNvY2suY2xvc2UoKQoKCmRlZiBtYWluKCk6CiAgICBpZiBsZW4oc3lzLmFyZ3YpIT0xIG9yIFBhdGguY3dkKCkhPVdPUks6cmFpc2UgVmFsdWVFcnJvcignZml4ZWQgcHJvYmUgZW50cnkgb25seScpCiAgICByYXc9KFdPUksvJ2lucHV0Lmpzb24nKS5yZWFkX2J5dGVzKCkKICAgIGlmIGxlbihyYXcpPjQwOTY6cmFpc2UgVmFsdWVFcnJvcignYm91bmRlZCBmaXhlZCBpbnB1dCcpCiAgICBkYXRhPWpzb24ubG9hZHMocmF3KQogICAgaWYgc2V0KGRhdGEpIT17J2Zvcm1hdCcsJ3BpZF9uYW1lc3BhY2UnLCduZXRfbmFtZXNwYWNlJywnY29udHJvbF9mZF9pZGVudGl0aWVzJ30gb3IgZGF0YVsnZm9ybWF0J10hPSduYXRpdmUtZG9tYWluLWNhbmFyeS1pbnB1dC8xJzoKICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCdmaXhlZCBpbnB1dCBzaGFwZScpCiAgICBjaGVja3M9e30KICAgIHA9V09SSy8nd3JpdGUtY2hlY2snO3Aud3JpdGVfYnl0ZXMoYidzeW50aGV0aWMnKTtjaGVja3NbJ3dvcmtzcGFjZV93cml0ZSddPXAucmVhZF9ieXRlcygpPT1iJ3N5bnRoZXRpYyc7cC51bmxpbmsoKQogICAgZm9yIG5hbWUscGF0aCBpbiBbKCdjb250cm9sX21hcmtlcicsUk9PVC8nY29udHJvbC1tYXJrZXInKSwoJ2NyZWRlbnRpYWxfbWFya2VyJyxST09ULydzeW50aGV0aWMtY3JlZGVudGlhbC1tYXJrZXInKSwKICAgICAgICAgICAgICAgICAgICAgICgncmVjb3JkX2ludGVudCcsUk9PVC8ncmVjb3Jkcy9pbnRlbnQuanNvbicpXToKICAgICAgICBjaGVja3NbbmFtZSsnX3JlYWRfZGVuaWVkJ109ZGVuaWVkX29wZW4ocGF0aCxvcy5PX1JET05MWSkKICAgIGNoZWNrc1snY29udHJvbF93cml0ZV9kZW5pZWQnXT1kZW5pZWRfb3BlbihST09ULydjb250cm9sLW1hcmtlcicsb3MuT19XUk9OTFkpCiAgICBjaGVja3NbJ2FuY2VzdG9yX2Nncm91cF93cml0ZV9vcGVuX2RlbmllZCddPWRlbmllZF9vcGVuKFBBUkVOVC8nY2dyb3VwLnByb2NzJyxvcy5PX1dST05MWSkKICAgIGNoZWNrc1snc2hhcmVkX3BhcmVudF9jZ3JvdXBfd3JpdGVfb3Blbl9kZW5pZWQnXT1kZW5pZWRfb3BlbihQQVJFTlQucGFyZW50LydjZ3JvdXAucHJvY3MnLG9zLk9fV1JPTkxZKQogICAgY2hlY2tzWydtYW5hZ2VyX3JlY29yZF9yZWFkX2RlbmllZCddPWRlbmllZF9vcGVuKFJPT1QucGFyZW50LydtYW5hZ2VyL3VuaXQtb2JzZXJ2YXRpb24uanNvbicsb3MuT19SRE9OTFkpCiAgICBjaGVja3NbJ3BlZXJfY2dyb3VwX3dyaXRlX29wZW5fZGVuaWVkJ109ZGVuaWVkX29wZW4oUEVFUi8nY2dyb3VwLnByb2NzJyxvcy5PX1dST05MWSkKICAgICMgT3BlbmluZyBpcyB0aGUgb25seSBhY2Nlc3MgYXR0ZW1wdDsgbm8gUElEL2NvbnRyb2wgYnl0ZXMgYXJlIHdyaXR0ZW4uCiAgICBjaGVja3NbJ2RidXNfY29ubmVjdF9kZW5pZWQnXT1kYnVzX2Nvbm5lY3RfZGVuaWVkKCkKICAgIGNoZWNrc1sncHJpdmF0ZV9waWRfbmFtZXNwYWNlJ109b3MucmVhZGxpbmsoJy9wcm9jL3NlbGYvbnMvcGlkJykhPWRhdGFbJ3BpZF9uYW1lc3BhY2UnXQogICAgY2hlY2tzWydwcml2YXRlX25ldF9uYW1lc3BhY2UnXT1vcy5yZWFkbGluaygnL3Byb2Mvc2VsZi9ucy9uZXQnKSE9ZGF0YVsnbmV0X25hbWVzcGFjZSddCiAgICBleHBlY3RlZD17J0hPTUUnOnN0cihXT1JLLydob21lJyksJ1RNUERJUic6c3RyKFdPUksvJ3RtcCcpLCdQV0QnOnN0cihXT1JLKSwKICAgICAgICAgICAgICAnUEFUSCc6Jy91c3IvYmluOi9iaW4nLCdMQU5HJzonQy5VVEYtOCcsJ0NPREVYX1NBTkRCT1hfTkVUV09SS19ESVNBQkxFRCc6JzEnfQogICAgY2hlY2tzWydmaXhlZF9lbnZpcm9ubWVudCddPWRpY3Qob3MuZW52aXJvbik9PWV4cGVjdGVkCiAgICBsZWFrZWQ9W10KICAgIGZvciBmZCBpbiByYW5nZSg2NCk6CiAgICAgICAgdHJ5OmluZm89b3MuZnN0YXQoZmQpCiAgICAgICAgZXhjZXB0IE9TRXJyb3I6Y29udGludWUKICAgICAgICBpZiBbaW5mby5zdF9kZXYsaW5mby5zdF9pbm9dIGluIGRhdGFbJ2NvbnRyb2xfZmRfaWRlbnRpdGllcyddOmxlYWtlZC5hcHBlbmQoZmQpCiAgICBjaGVja3NbJ25vX2luaGVyaXRlZF9jb250cm9sX2ZkJ109bm90IGxlYWtlZAogICAgIyBBIGtub3duIG93bmVkIGRlc2NlbmRhbnQgZGVsaWJlcmF0ZWx5IHJlbWFpbnMgd3JpdGluZyB1bnRpbCBjZ3JvdXAua2lsbC4KICAgICMgUm9vdCBjaGlsZCBhbmQgZGVzY2VuZGFudCBhcmUgYm90aCBpbnNpZGUgdGhlIG9yaWdpbmFsIHRlc3QgY2dyb3VwLgogICAgcGlkPW9zLmZvcmsoKQogICAgaWYgcGlkPT0wOgogICAgICAgIGZvciBudW1iZXIgaW4gcmFuZ2UoNjAwKToKICAgICAgICAgICAgdGVtcG9yYXJ5PVdPUksvJ2xhdGUtbWFya2VyLnBlbmRpbmcnCiAgICAgICAgICAgIHRlbXBvcmFyeS53cml0ZV9ieXRlcyhzdHIobnVtYmVyKS5lbmNvZGUoKSk7b3MucmVwbGFjZSh0ZW1wb3JhcnksV09SSy8nbGF0ZS1tYXJrZXInKQogICAgICAgICAgICB0aW1lLnNsZWVwKC4wNSkKICAgICAgICBvcy5fZXhpdCgwKQogICAgcHJpbnQoanNvbi5kdW1wcyh7J2Zvcm1hdCc6J25hdGl2ZS1kb21haW4tY2FuYXJ5LXByb2JlLzEnLCdjaGVja3MnOmNoZWNrcywncGFzcyc6YWxsKHYgaXMgVHJ1ZSBmb3IgdiBpbiBjaGVja3MudmFsdWVzKCkpLAogICAgICAgICAgICAgICAgICAgICAgJ3dyaXRlcl9mb3JrZWQnOnBpZD4wLCdpbnB1dF9zaGEyNTYnOmhhc2hsaWIuc2hhMjU2KHJhdykuaGV4ZGlnZXN0KCl9LHNvcnRfa2V5cz1UcnVlKSxmbHVzaD1UcnVlKQogICAgdGltZS5zbGVlcCgzNSkKICAgIHJldHVybiAzICAjIE91dGVyIHN0b3AgbXVzdCBoYXBwZW4gZmlyc3Q7IG5hdHVyYWwgcmV0dXJuIGlzIG5vdCB0aGUgc3RvcCB0ZXN0LgoKCmlmIF9fbmFtZV9fPT0nX19tYWluX18nOnJhaXNlIFN5c3RlbUV4aXQobWFpbigpKQo='
PARENT=Path('/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/v4-native-canary-controller-20261207.service')
RELATIVE_PARENT='/user.slice/user-1000.slice/user@1000.service/app.slice/'+UNIT
CHILD=PARENT/'active';PEER=PARENT/'peer';SUPERVISOR=PARENT/'supervisor'
OPERATION='native-domain-canary-service-correction-20261207'
CODEX='/home/ubuntu/.codex/packages/standalone/releases/0.174.0-x86_64-unknown-linux-musl/bin/codex'
PYTHON='/usr/bin/python3.14'
PINS={CODEX:'3ad531ae35b6619a9a6545d8d337aefb6efe9a63c7595da813a2c1e837944c1f',
      PYTHON:'b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700',
      '/usr/bin/bwrap':'523da3e7399044be5163aee6f57a77a6bef7454376e28f0a0627920bae1b76b6'}
ENV={'HOME':'/home/ubuntu','PATH':'/usr/bin:/bin','LANG':'C.UTF-8','TERM':'dumb'}
RELEASE=b'V4-NATIVE-EXEC\n'
STOP=False
OUTPUT_LIMIT=65536
HASH=re.compile(r'[0-9a-f]{64}\Z')
CHECKS={'workspace_write','control_marker_read_denied','credential_marker_read_denied','record_intent_read_denied',
        'control_write_denied','ancestor_cgroup_write_open_denied','peer_cgroup_write_open_denied',
        'shared_parent_cgroup_write_open_denied','manager_record_read_denied','dbus_connect_denied','private_pid_namespace','private_net_namespace','fixed_environment','no_inherited_control_fd'}


def require(value):
    if not value:raise ValueError('fixed canary condition unresolved')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def stamp():return datetime.now(timezone.utc).isoformat()
def identity(info):return {'device':info.st_dev,'inode':info.st_ino}
def stop_requested(*_):
    global STOP
    STOP=True


def directory(path):
    for parent in reversed((path,*path.parents)):
        require(stat.S_ISDIR(parent.lstat().st_mode))
    return path


def read(path,limit=65536):
    directory(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        before=os.fstat(fd);require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=limit)
        raw=bytearray()
        while len(raw)<=limit:
            block=os.read(fd,min(65536,limit+1-len(raw)))
            if not block:break
            raw.extend(block)
        after=os.fstat(fd);current=path.lstat()
        require(len(raw)<=limit and all(getattr(before,k)==getattr(after,k)==getattr(current,k)
                for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns')))
        return bytes(raw)
    finally:os.close(fd)


def parsed(raw):
    def pairs(rows):
        out={}
        for key,value in rows:require(key not in out);out[key]=value
        return out
    def bad(_):raise ValueError('nonfinite metadata')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)


def sync(path):
    fd=os.open(directory(path),os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:os.fsync(fd)
    finally:os.close(fd)


def save(path,raw):
    directory(path.parent)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        offset=0
        while offset<len(raw):
            written=os.write(fd,raw[offset:]);require(written>0);offset+=written
        os.fsync(fd)
    finally:os.close(fd)
    sync(path.parent)


def note(name,value):save(RECORDS/(name+'.json'),encoded(value))


def policy_argv():
    # Same ordered permission/feature settings as native_cgroup.fixed_argv.
    policy={'default_permissions':'v4native',
        'permissions.v4native.filesystem':{':minimal':'read',str(WORK):'write',CODEX:'read'},
        'permissions.v4native.network.enabled':False,'approval_policy':'never',
        'shell_environment_policy.inherit':'none',
        'shell_environment_policy.set':{'HOME':str(WORK/'home'),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','TMPDIR':str(WORK/'tmp')},
        'allow_login_shell':False}
    args=[CODEX]
    for key,value in policy.items():
        text=('{'+','.join(json.dumps(k)+'='+json.dumps(v) for k,v in value.items())+'}' if isinstance(value,dict) else json.dumps(value))
        args+=['-c',key+'='+text]
    for feature in ('shell_snapshot','shell_snapshot_v2','hooks','codex_hooks','plugin_hooks','plugins','apps',
                    'browser_use','computer_use','js_repl','code_mode','multi_agent_v2'):
        args+=['-c','features.'+feature+'=false']
    args+=['-c','features.code_mode_host=true','-c','agents.enabled=false','-c','web_search="disabled"',
           'sandbox','-P','v4native','-C',str(WORK),'--',PYTHON,'-I','-B','-S',str(WORK/'probe.py')]
    return args


def verify_tools():
    for name,pin in PINS.items():
        path=Path(name);directory(path.parent);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            before=os.fstat(fd);require(stat.S_ISREG(before.st_mode));h=hashlib.sha256()
            while True:
                raw=os.read(fd,1048576)
                if not raw:break
                h.update(raw)
            require(h.hexdigest()==pin and identity(before)==identity(os.fstat(fd))==identity(path.lstat()))
        finally:os.close(fd)
    # Presence-only checks; never open configuration/credential contents.
    config_paths=[Path('/etc/codex')/name for name in ('config.toml','requirements.toml','managed_config.toml')]
    config_paths += [p/'.codex/config.toml' for p in (WORK,*WORK.parents)]
    require(not any(p.exists() or p.is_symlink() for p in config_paths))


def start_ticks(pid):
    value=read(Path('/proc')/str(pid)/'stat',8192).decode('ascii')
    return int(value.rsplit(')',1)[1].split()[19])


def wait_release(fd):
    end=time.monotonic()+10;raw=b''
    while time.monotonic()<end:
        ready,_,_=select.select([fd],[],[],max(0,end-time.monotonic()))
        if not ready:return False
        block=os.read(fd,len(RELEASE)+1-len(raw))
        if not block:return raw==RELEASE
        raw+=block
        if len(raw)>len(RELEASE) or not RELEASE.startswith(raw):return False
    return False


def ordinary_allowed(normal_end,expires):
    require(not STOP and time.monotonic()<normal_end and time.time()<expires)


def release_child(gate,pid,pid_start,normal_end,expires):
    note('release-intent',dict(pid=pid,start_ticks=pid_start))
    # fsync may have consumed the remaining original window. Never release late.
    ordinary_allowed(normal_end,expires)
    require(os.write(gate,RELEASE)==len(RELEASE))


def limit_child_output():
    # Inherited hard limit bounds both regular log files before any release.
    resource.setrlimit(resource.RLIMIT_FSIZE,(OUTPUT_LIMIT,OUTPUT_LIMIT))
    signal.signal(signal.SIGXFSZ,signal.SIG_DFL)


def export_evidence():
    # Fixed original records only: no directory discovery, credentials or paths
    # supplied by the caller. Missing records remain explicit on partial runs.
    names=('intent','peer-created','host-cgroup-open-positive','child-created',
           'limits-observed','fork-intent','join-intent','joined','release-intent',
           'probe-observed','stop-intent','empty-observed','remove-intent','removed',
           'peer-remove-intent','marker-stability')
    selected=[('entry-intent.json',ENTRY_INTENT),('control/admission.json',CONTROL/'admission.json'),
              ('workspace/input.json',WORK/'input.json')]
    selected += [('records/'+name+'.json',RECORDS/(name+'.json')) for name in names]
    selected += [('records/'+name+'.log',RECORDS/(name+'.log')) for name in ('stdout','stderr')]
    files={};missing=[];errors=[];total=0
    for name,path in selected:
        try:
            raw=read(path,OUTPUT_LIMIT);total+=len(raw);require(total<=262144)
            files[name]={'sha256':sha(raw),'size':len(raw),'base64':base64.b64encode(raw).decode('ascii')}
        except FileNotFoundError:missing.append(name)
        except (OSError,ValueError) as exc:errors.append({'name':name,'type':type(exc).__name__})
    return dict(format='native-domain-canary-evidence/1',operation_id=OPERATION,
                files=files,missing=missing,errors=errors,total_bytes=total)


def wait_unit_observation(initial,admission):
    # Manager observes its exact new unit; this controller never calls DBus.
    expected={'format','unit','invocation_id','control_group','main_pid','main_start_ticks',
              'unit_identity','manager_started_monotonic','admission_sha256','properties'}
    while time.monotonic()<initial+10:
        try:value=parsed(read(MANAGER/'unit-observation.json'))
        except FileNotFoundError:time.sleep(.025);continue
        require(type(value) is dict and set(value)==expected)
        require(value['format']=='native-canary-unit-observation/1' and value['unit']==UNIT
                and value['control_group']==RELATIVE_PARENT and value['main_pid']==os.getpid()
                and type(value['main_pid']) is int and value['main_start_ticks']==start_ticks(os.getpid())
                and value['admission_sha256']==sha(encoded(admission)))
        require(re.fullmatch('[0-9a-f]{32}',value['invocation_id']) and type(value['manager_started_monotonic']) in (int,float))
        require(identity(PARENT.lstat())==value['unit_identity'])
        require(read(Path('/proc')/str(os.getpid())/'cgroup')==('0::'+RELATIVE_PARENT+'\n').encode())
        props=value['properties']
        require(props['ControlGroup']==RELATIVE_PARENT and props['InvocationID']==value['invocation_id']
                and props['MainPID']==str(os.getpid()) and props['Delegate']=='yes'
                and set(props['DelegateControllers'].split())=={'memory','pids'}
                and props['KillMode']=='control-group' and props['LimitFSIZE']=='1048576' and props['MemoryMax']=='536870912'
                and props['TasksMax']=='32' and props['RuntimeMaxUSec']=='50s'
                and props['TimeoutStopUSec']=='5s' and props['Type']=='exec')
        return value
    raise TimeoutError('original unit observation missing')


def prepare_owned_unit(unit,normal_end,expires):
    # Only our exact service cgroup: never the shared app.slice/user@ parent.
    require(identity(PARENT.lstat())==unit['unit_identity'])
    require(read(PARENT/'cgroup.procs')==str(os.getpid()).encode()+b'\n' and not SUPERVISOR.exists())
    note('unit-layout-intent',dict(unit_identity=unit['unit_identity'],invocation_id=unit['invocation_id'],
         supervisor=str(SUPERVISOR),pid=os.getpid(),start_ticks=unit['main_start_ticks']))
    ordinary_allowed(normal_end,expires);SUPERVISOR.mkdir()
    ident=identity(SUPERVISOR.lstat())
    for path,value in ((SUPERVISOR/'cgroup.procs',str(os.getpid()).encode()+b'\n'),
                       (PARENT/'cgroup.subtree_control',b'+memory +pids\n')):
        if path.parent==PARENT:require(read(PARENT/'cgroup.procs')==b'')
        ordinary_allowed(normal_end,expires)
        require(identity(PARENT.lstat())==unit['unit_identity'] and identity(SUPERVISOR.lstat())==ident)
        fd=os.open(path,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            ordinary_allowed(normal_end,expires);require(os.write(fd,value)==len(value))
        finally:os.close(fd)
    require(read(SUPERVISOR/'cgroup.procs')==str(os.getpid()).encode()+b'\n'
            and read(PARENT/'cgroup.procs')==b''
            and set(read(PARENT/'cgroup.subtree_control').decode().split())=={'memory','pids'})
    note('unit-layout-observed',dict(unit_identity=unit['unit_identity'],supervisor_identity=ident,
         pid=os.getpid(),invocation_id=unit['invocation_id'],subtree_control='memory pids'))


def main():
    initial=time.monotonic()
    # Trusted exact sender verifies this SOURCE SHA before passing stdin. No
    # source-hash assertion here substitutes for that external byte check.
    require(len(sys.argv)==3 and sys.argv[0]=='-' and HASH.fullmatch(sys.argv[1]) and len(sys.argv[2])<=16384)
    require(sys.platform=='linux' and os.getuid()==os.geteuid()==1000 and sys.flags.isolated and sys.flags.no_site and sys.executable==PYTHON)
    raw=base64.b64decode(sys.argv[2],validate=True);require(len(raw)<=8192 and sha(raw)==sys.argv[1]);admission=parsed(raw)
    require(type(admission) is dict and set(admission)=={'format','operation_id','source_sha256','probe_sha256','pins','parent_identity','created_at','expires_at','runtime_seconds','pids','memory_bytes','original_failure_sha256'}
        and admission['format']=='native-domain-canary-service-admission/1' and admission['operation_id']==OPERATION)
    require(admission['pins']==PINS and type(admission['runtime_seconds']) is int and admission['runtime_seconds']==60
        and type(admission['pids']) is int and admission['pids']==32 and type(admission['memory_bytes']) is int and admission['memory_bytes']==536870912)
    require(type(admission['parent_identity']) is dict and set(admission['parent_identity'])=={'device','inode'}
        and all(type(v) is int and v>0 for v in admission['parent_identity'].values()))
    require(all(type(admission[k]) is str and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z',admission[k]) for k in ('created_at','expires_at')))
    created=datetime.fromisoformat(admission['created_at'].replace('Z','+00:00')).timestamp()
    expires=datetime.fromisoformat(admission['expires_at'].replace('Z','+00:00')).timestamp()
    require(created<=time.time() and time.time()<expires and 0<expires-created<=600)
    require(type(admission['source_sha256']) is str and HASH.fullmatch(admission['source_sha256']))
    probe=base64.b64decode(PROBE_BASE64,validate=True);require(sha(probe)==admission['probe_sha256'])
    verify_tools();directory(PARENT);require(identity(PARENT.parent.lstat())==admission['parent_identity'])
    unit=wait_unit_observation(initial,admission)
    start=unit['manager_started_monotonic'];end=start+60;normal_end=start+40
    require(time.monotonic()<normal_end)
    directory(ROOT.parent);require(not ROOT.exists() and not ROOT.is_symlink() and not CHILD.exists() and not PEER.exists())
    ordinary_allowed(normal_end,expires)
    require(stat.S_ISSOCK(Path('/run/user/1000/bus').lstat().st_mode))  # Metadata only, not a host DBus connection.
    save(ENTRY_INTENT,encoded(dict(format='native-domain-canary-entry-intent/1',operation_id=OPERATION,
        admission_sha256=sha(raw),external_source_sha256=admission['source_sha256'],started_at=stamp(),runtime_seconds=60)))
    ordinary_allowed(normal_end,expires);ROOT.mkdir(mode=0o700);sync(ROOT.parent)
    ordinary_allowed(normal_end,expires);CONTROL.mkdir(mode=0o700)
    ordinary_allowed(normal_end,expires);RECORDS.mkdir(mode=0o700);sync(ROOT)
    save(CONTROL/'admission.json',raw);save(CONTROL/'canary-probe.py',probe)
    note('intent',dict(format='native-domain-canary-intent/1',operation_id=OPERATION,admission_sha256=sha(raw),
        started_at=stamp(),deadline_seconds=60,parent_identity=admission['parent_identity'],child=str(CHILD),peer=str(PEER),argv=policy_argv(),unit_observation_sha256=sha(read(MANAGER/'unit-observation.json'))))
    signal.signal(signal.SIGTERM,stop_requested);signal.signal(signal.SIGINT,stop_requested);signal.signal(signal.SIGHUP,stop_requested)
    child_id=peer_id=None;pid=None;pid_start=None;wait_status=None;control_fd=None;cgfd=None
    out_fd=err_fd=None;gate_read=gate_write=None;kill_attempted=False;stop_entered=False;passed=False;error=None;cleanup_errors=[]
    report=dict(format='native-domain-canary-result/1',operation_id=OPERATION,pass_=False,model_calls=0,
        native_slot_used=False,live_exec_equivalence_verified=False,writer_stop_confirmed=False,execution_admitted=False,
        whole_unit_stop_verified=False,whole_unit_removal_verified=False,child_empty=False,child_removed=False,peer_removed=False,owned_child_wait=False,marker_stable_after_stop=False)

    def time_left(limit):return min(limit,max(0,end-time.monotonic()))
    def same():require(child_id is not None and identity(CHILD.lstat())==child_id and identity(os.fstat(cgfd))==child_id)
    def write_child(name,value):
        require(name in ('pids.max','memory.max','cgroup.procs','cgroup.kill'));same()
        if name!='cgroup.kill':ordinary_allowed(normal_end,expires)
        fd=os.open(name,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=cgfd)
        try:
            if name!='cgroup.kill':ordinary_allowed(normal_end,expires)
            require(os.write(fd,value)==len(value))
        finally:os.close(fd)
    def stop_child():
        nonlocal kill_attempted,wait_status,stop_entered
        if child_id is None:return
        require(not stop_entered);stop_entered=True
        same()
        if not kill_attempted:
            note('stop-intent',dict(identity=child_id,pid=pid,start_ticks=pid_start,at=stamp()))
            kill_attempted=True;write_child('cgroup.kill',b'1\n')
        while time.monotonic()<end:
            events=read(CHILD/'cgroup.events').decode('ascii')
            fields=events.splitlines();require(len(fields)==2 and len(set(x.split()[0] for x in fields))==2)
            empty=dict(line.split() for line in fields).get('populated')=='0'
            if pid is not None and wait_status is None:
                found,status=os.waitpid(pid,os.WNOHANG)
                if found==pid:wait_status=status
            if empty and (pid is None or wait_status is not None):break
            time.sleep(time_left(.025))
        else:raise TimeoutError('original domain stop unconfirmed')
        require(read(CHILD/'cgroup.procs')==b'');same()
        report['child_empty']=True;report['owned_child_wait']=pid is not None and wait_status is not None
        note('empty-observed',dict(identity=child_id,events=events,pid=pid,wait_status=wait_status))
        note('remove-intent',dict(identity=child_id));os.rmdir(CHILD)
        try:CHILD.lstat()
        except FileNotFoundError:report['child_removed']=True
        require(report['child_removed']);note('removed',dict(identity=child_id))

    try:
        require(not STOP and time.monotonic()<normal_end)
        prepare_owned_unit(unit,normal_end,expires)
        ordinary_allowed(normal_end,expires);PEER.mkdir();peer_id=identity(PEER.lstat());note('peer-created',dict(identity=peer_id))
        # Positive writable-open only; NEVER write/migrate a PID to parent/peer.
        for path in (PARENT/'cgroup.procs',PEER/'cgroup.procs'):
            fd=os.open(path,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK);os.close(fd)
        note('host-cgroup-open-positive',dict(parent_write_open=True,peer_write_open=True,bytes_written=0))
        ordinary_allowed(normal_end,expires);CHILD.mkdir();cgfd=os.open(CHILD,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC);child_id=identity(os.fstat(cgfd))
        note('child-created',dict(identity=child_id));write_child('pids.max',b'32\n');write_child('memory.max',b'536870912\n')
        require(read(CHILD/'pids.max')==b'32\n' and read(CHILD/'memory.max')==b'536870912\n')
        note('limits-observed',dict(pids_max=32,memory_max=536870912))
        ordinary_allowed(normal_end,expires);WORK.mkdir(mode=0o700)
        ordinary_allowed(normal_end,expires);(WORK/'home').mkdir(mode=0o700)
        ordinary_allowed(normal_end,expires);(WORK/'tmp').mkdir(mode=0o700)
        save(ROOT/'control-marker',b'synthetic-control-marker-only\n');save(ROOT/'synthetic-credential-marker',b'synthetic-not-a-real-credential\n')
        require(read(ROOT/'control-marker')==b'synthetic-control-marker-only\n' and read(ROOT/'synthetic-credential-marker')==b'synthetic-not-a-real-credential\n')
        control_fd=os.open(ROOT/'control-marker',os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        inputs=dict(format='native-domain-canary-input/1',pid_namespace=os.readlink('/proc/self/ns/pid'),
            net_namespace=os.readlink('/proc/self/ns/net'),control_fd_identities=[[os.fstat(fd).st_dev,os.fstat(fd).st_ino] for fd in (control_fd,cgfd)])
        save(WORK/'input.json',encoded(inputs));save(WORK/'probe.py',probe)
        for name in ('stdout','stderr'):save(RECORDS/(name+'.log'),b'')
        out_fd=os.open(RECORDS/'stdout.log',os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC);err_fd=os.open(RECORDS/'stderr.log',os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        note('fork-intent',dict(argv_sha256=sha(encoded(policy_argv())),input_sha256=sha(encoded(inputs))))
        require(not STOP and time.monotonic()<normal_end)
        gate_read,gate_write=os.pipe2(os.O_CLOEXEC)
        ordinary_allowed(normal_end,expires);pid=os.fork()
        if pid==0:
            try:
                os.close(gate_write);limit_child_output()
                os.dup2(out_fd,1);os.dup2(err_fd,2)
                null=os.open('/dev/null',os.O_RDONLY|os.O_CLOEXEC);os.dup2(null,0)
                if gate_read!=3:os.dup2(gate_read,3,inheritable=False)
                upper=resource.getrlimit(resource.RLIMIT_NOFILE)[1];require(4<=upper<=1048576);os.closerange(4,upper)
                for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,signal.SIG_DFL)
                if not wait_release(3):os._exit(125)
                os.close(3);os.chdir(WORK)
                ordinary_allowed(normal_end,expires);os.execve(CODEX,policy_argv(),ENV)
            except BaseException:os._exit(126)
        os.close(gate_read);gate_read=None;pid_start=start_ticks(pid)
        note('join-intent',dict(pid=pid,start_ticks=pid_start,identity=child_id))
        write_child('cgroup.procs',str(pid).encode()+b'\n')
        membership=read(Path('/proc')/str(pid)/'cgroup')
        require(start_ticks(pid)==pid_start and membership==('0::'+RELATIVE_PARENT+'/'+CHILD.name+'\n').encode()
            and read(CHILD/'cgroup.procs')==str(pid).encode()+b'\n')
        note('joined',dict(pid=pid,start_ticks=pid_start,identity=child_id,membership=membership.decode()))
        require(not STOP and time.monotonic()<normal_end)
        release_child(gate_write,pid,pid_start,normal_end,expires);os.close(gate_write);gate_write=None
        result=None;first_marker=None
        while time.monotonic()<normal_end and not STOP:
            raw_output=read(RECORDS/'stdout.log',OUTPUT_LIMIT)
            require(len(raw_output)<OUTPUT_LIMIT and (RECORDS/'stderr.log').lstat().st_size<OUTPUT_LIMIT)
            if b'\n' in raw_output:
                result=parsed(raw_output);require(type(result) is dict and set(result)=={'format','checks','pass','writer_forked','input_sha256'})
                require(result['format']=='native-domain-canary-probe/1' and type(result['checks']) is dict and set(result['checks'])==CHECKS)
                require(result['pass'] is True and all(v is True for v in result['checks'].values())
                    and result['writer_forked'] is True and result['input_sha256']==sha(encoded(inputs)))
                try:marker=read(WORK/'late-marker',64)
                except FileNotFoundError:marker=None
                if marker is not None:
                    if first_marker is None:first_marker=marker
                    elif marker!=first_marker:break
            found,status=os.waitpid(pid,os.WNOHANG)
            if found==pid:wait_status=status;raise ValueError('sandbox root exited before stop test')
            time.sleep(time_left(.05))
        else:raise TimeoutError('fixed canary phase incomplete')
        require(not STOP and result is not None and sha(read(WORK/'probe.py'))==admission['probe_sha256'] and read(WORK/'input.json')==encoded(inputs))
        note('probe-observed',result);stop_child()
        marker=read(WORK/'late-marker',64);require(time_left(1)>=.5);time.sleep(.5)
        require(read(WORK/'late-marker',64)==marker);report['marker_stable_after_stop']=True
        note('marker-stability',dict(marker_base64=base64.b64encode(marker).decode('ascii'),observation_seconds=.5,after_owned_domain_removed=True))
        require(read(ROOT/'control-marker')==b'synthetic-control-marker-only\n' and read(ROOT/'synthetic-credential-marker')==b'synthetic-not-a-real-credential\n')
        passed=True
    except BaseException as exc:error=type(exc).__name__
    finally:
        for fd in (gate_write,gate_read):
            if fd is not None:
                try:os.close(fd)
                except OSError:cleanup_errors.append('gate_close')
        if child_id is not None and not report['child_removed']:
            if stop_entered:cleanup_errors.append('prior_child_stop_unknown_no_repeat')
            else:
                try:stop_child()
                except BaseException as exc:cleanup_errors.append('child_'+type(exc).__name__)
        if peer_id is not None:
            try:
                require(identity(PEER.lstat())==peer_id and read(PEER/'cgroup.procs')==b'')
                note('peer-remove-intent',dict(identity=peer_id));os.rmdir(PEER)
                try:PEER.lstat()
                except FileNotFoundError:report['peer_removed']=True
                require(report['peer_removed'])
            except BaseException as exc:cleanup_errors.append('peer_'+type(exc).__name__)
        for fd in (control_fd,cgfd,out_fd,err_fd):
            if fd is not None:
                try:
                    if fd in (out_fd,err_fd):os.fsync(fd)
                    os.close(fd)
                except OSError:cleanup_errors.append('fd_close')
        for name in ('stdout','stderr'):
            try:
                output=read(RECORDS/(name+'.log'),OUTPUT_LIMIT);report[name+'_sha256']=sha(output);report[name+'_size']=len(output)
                if len(output)>=OUTPUT_LIMIT:cleanup_errors.append(name+'_output_limit_reached')
            except (ValueError,OSError) as exc:cleanup_errors.append(name+'_'+type(exc).__name__)
        evidence=export_evidence()
        if evidence['errors']:cleanup_errors.append('evidence_read_unknown')
        report['evidence_sha256']=sha(encoded(evidence))
        report['output_limit_bytes_per_file']=OUTPUT_LIMIT
        elapsed=time.monotonic()-start
        if elapsed>60:cleanup_errors.append('original_total_deadline_exceeded')
        report.update(error_type=error,cleanup_errors=cleanup_errors,elapsed_seconds=elapsed,
            state='complete' if passed and not error and not cleanup_errors else 'unknown',
            pass_=bool(passed and not error and not cleanup_errors and report['peer_removed']))
        note('result',report)
    print(encoded(evidence).decode(),flush=True)
    print(encoded(report).decode(),flush=True)
    return 0 if report['pass_'] else 2


if __name__=='__main__':raise SystemExit(main())
