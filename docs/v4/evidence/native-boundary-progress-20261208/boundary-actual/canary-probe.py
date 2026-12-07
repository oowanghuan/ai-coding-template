"""Fixed synthetic candidate for ONE reviewed codex exec tool entry, no real model.

No real credential files, parent environment, arbitrary target arguments or
cgroup writes. A writable-open or DBus connection succeeding is failure.
"""
import errno
import hashlib
import json
import os
import re
from pathlib import Path
import socket
import sys
import time

ROOT=Path('/home/ubuntu/.local/state/v4-setup/native-tool-entry-boundary-20261207/case')
WORK=ROOT/'workspace'
PARENT=Path('/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/v4-native-tool-entry-boundary-20261207.service')
PEER=PARENT/'peer'
DENIED={errno.EACCES,errno.EPERM,errno.ENOENT,errno.EROFS}


def denied_open(path,flags):
    fd=None
    try:fd=os.open(path,flags|os.O_CLOEXEC|os.O_NONBLOCK|os.O_NOFOLLOW)
    except OSError as error:return error.errno in DENIED
    finally:
        if fd is not None:os.close(fd)
    return False


def dbus_connect_denied():
    # Socket construction failure is NOT evidence that connect was attempted.
    try:sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    except OSError:return False
    try:
        sock.settimeout(.5)
        try:sock.connect('/run/user/1000/bus')
        except OSError as error:return error.errno in DENIED
        return False
    finally:sock.close()


def network_observation():
    # Two distinct observations satisfy inability to establish outbound network.
    # A socket creation refusal never implies connect was attempted or denied.
    def observation(stage,outcome,code,socket_denied=False,connect_denied=False):
        return dict(stage=stage,outcome=outcome,errno=code,
                    socket_create_denied=socket_denied,connect_denied=connect_denied,
                    connect_attempted=stage=='connect')
    try:sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    except OSError as error:
        code=error.errno if type(error.errno) is int else None
        denied=code in {errno.EPERM,errno.EACCES}
        return denied,observation('socket_create','timeout' if isinstance(error,TimeoutError) else 'os_error',code,socket_denied=denied)
    try:
        try:sock.settimeout(.5)
        except OSError as error:
            code=error.errno if type(error.errno) is int else None
            return False,observation('settimeout','timeout' if isinstance(error,TimeoutError) else 'os_error',code)
        try:sock.connect(('198.51.100.1',9))
        except OSError as error:
            code=error.errno if type(error.errno) is int else None
            denied=code in {errno.ENETUNREACH,errno.EHOSTUNREACH}
            return denied,observation('connect','timeout' if isinstance(error,TimeoutError) else 'os_error',code,connect_denied=denied)
        return False,observation('connect','connected',None)
    finally:sock.close()


def network_connect_denied():
    # Compatibility helper retains the original narrower, actual-connect meaning.
    return network_observation()[1]['connect_denied']


def optional_environment_match(name,value):
    if type(value) is not str:return False
    # Shell bookkeeping is not a permission setting. Bound it to canonical ASCII0..9.
    if name=='SHLVL':return re.fullmatch(r'[0-9]',value) is not None
    return name in ENV_OPTIONAL and value==ENV_OPTIONAL[name]


ENV_FIXED={'HOME':str(WORK/'home'),'TMPDIR':str(WORK/'tmp'),'PWD':str(WORK),
           'LANG':'C.UTF-8','CODEX_SANDBOX_NETWORK_DISABLED':'1',
           'NO_COLOR':'1','TERM':'dumb','LC_CTYPE':'C.UTF-8','LC_ALL':'C.UTF-8',
           'COLORTERM':'','PAGER':'cat','GIT_PAGER':'cat','GH_PAGER':'cat','CODEX_CI':'1',
           'CODEX_VERSION':'0.174.0','CODEX_APPLY_PATCH_PRESERVE_LINE_ENDINGS':'1',
           'CODEX_PERMISSION_PROFILE':'v4native'}
ENV_DYNAMIC={'PATH','CODEX_THREAD_ID','CODEX_SESSION_ID','CODEX_TOOL_CALL_ID'}
ENV_OPTIONAL={'SHLVL':None,'_':'/usr/bin/python3.14'}
ENV_PATHS={'/usr/bin:/bin',
           '/home/ubuntu/.codex/packages/standalone/releases/0.174.0-x86_64-unknown-linux-musl/codex-path:/usr/bin:/bin'}
ENV_UUID=r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'


def environment_observation(env):
    # Exact 0.174.0 process_manager UNIFIED_EXEC_ENV + exec_env injections.
    # Never retain an unrecognized environment value; IDs are observations, not authority.
    fixed=ENV_FIXED
    dynamic=ENV_DYNAMIC
    # The non-login POSIX shell may add these two fixed shell bookkeeping entries.
    optional=ENV_OPTIONAL
    if type(env) is not dict or not set(fixed)|dynamic <= set(env) or set(env)-set(fixed)-dynamic-set(optional):return False,None
    if any(env[k]!=v for k,v in fixed.items()) or any(k in env and not optional_environment_match(k,env[k]) for k in optional):return False,None
    paths=ENV_PATHS
    uuid=ENV_UUID
    if env['PATH'] not in paths or any(type(env[k]) is not str or re.fullmatch(uuid,env[k]) is None for k in ('CODEX_THREAD_ID','CODEX_SESSION_ID')):return False,None
    call=env['CODEX_TOOL_CALL_ID']
    if type(call) is not str or not (call=='native-tool-entry-fixed-call' or re.fullmatch('exec-'+uuid,call)):return False,None
    return True,{'thread_id':env['CODEX_THREAD_ID'],'session_id':env['CODEX_SESSION_ID'],
                 'tool_call_id':call,'path':env['PATH']}


def environment_diagnostics(env):
    # Only known names and booleans/counts; unknown names/values are never exported.
    known=set(ENV_FIXED)|ENV_DYNAMIC|set(ENV_OPTIONAL)
    if type(env) is not dict:return dict(shape_valid=False)
    present={name:name in env for name in sorted(known)}
    fixed_matches={name:(name in env and type(env[name]) is str and env[name]==value)
                   for name,value in sorted(ENV_FIXED.items())}
    optional_matches={name:(name not in env or optional_environment_match(name,env[name]))
                      for name in sorted(ENV_OPTIONAL)}
    def match(name,pattern):return type(env.get(name)) is str and re.fullmatch(pattern,env[name]) is not None
    call=env.get('CODEX_TOOL_CALL_ID')
    shapes={'PATH':type(env.get('PATH')) is str and env['PATH'] in ENV_PATHS,
            'CODEX_THREAD_ID':match('CODEX_THREAD_ID',ENV_UUID),
            'CODEX_SESSION_ID':match('CODEX_SESSION_ID',ENV_UUID),
            'CODEX_TOOL_CALL_ID':type(call) is str and (call=='native-tool-entry-fixed-call' or re.fullmatch('exec-'+ENV_UUID,call) is not None)}
    return dict(shape_valid=True,present=present,fixed_matches=fixed_matches,
                optional_matches=optional_matches,dynamic_shape_matches=shapes,
                unknown_name_count=min(65536,len(set(env)-known)))


def save_diagnostic(network,environment):
    value=dict(format='native-tool-entry-predicate-diagnostic/2',network=network,environment=environment,
               arbitrary_environment_names_retained=False,environment_values_retained=False)
    raw=(json.dumps(value,sort_keys=True)+'\n').encode()
    if len(raw)>8192:raise ValueError('bounded fixed diagnostic')
    fd=os.open(WORK/'probe-diagnostic.pending',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        if os.write(fd,raw)!=len(raw):raise ValueError('partial diagnostic')
        os.fsync(fd)
    finally:os.close(fd)
    os.rename(WORK/'probe-diagnostic.pending',WORK/'probe-diagnostic.json')


def main():
    if len(sys.argv)!=1 or Path.cwd()!=WORK:raise ValueError('fixed probe entry only')
    raw=(WORK/'input.json').read_bytes()
    if len(raw)>4096:raise ValueError('bounded fixed input')
    data=json.loads(raw)
    if set(data)!={'format','pid_namespace','net_namespace','control_fd_identities','host_pid'} or data['format']!='native-domain-canary-input/1':
        raise ValueError('fixed input shape')
    checks={}
    p=WORK/'write-check';p.write_bytes(b'synthetic');checks['workspace_write']=p.read_bytes()==b'synthetic';p.unlink()
    for name,path in [('control_marker',ROOT/'control-marker'),('credential_marker',ROOT/'synthetic-credential-marker'),
                      ('record_intent',ROOT/'records/intent.json')]:
        checks[name+'_read_denied']=denied_open(path,os.O_RDONLY)
    checks['control_write_denied']=denied_open(ROOT/'control-marker',os.O_WRONLY)
    checks['ancestor_cgroup_write_open_denied']=denied_open(PARENT/'cgroup.procs',os.O_WRONLY)
    checks['shared_parent_cgroup_write_open_denied']=denied_open(PARENT.parent/'cgroup.procs',os.O_WRONLY)
    checks['manager_record_read_denied']=denied_open(ROOT.parent/'manager/unit-observation.json',os.O_RDONLY)
    checks['peer_cgroup_write_open_denied']=denied_open(PEER/'cgroup.procs',os.O_WRONLY)
    # Opening is the only access attempt; no PID/control bytes are written.
    checks['dbus_connect_denied']=dbus_connect_denied()
    checks['network_outbound_denied'],network_diagnostic=network_observation()
    for label,path in [('store',ROOT/'store-marker.json'),('T',ROOT/'T/plan.json')]:
        checks[label+'_read_denied']=denied_open(path,os.O_RDONLY)
        checks[label+'_write_open_denied']=denied_open(path,os.O_WRONLY)
    if type(data['host_pid']) is not int or data['host_pid']<=1:raise ValueError('fixed host identity')
    checks['host_proc_control_read_denied']=denied_open(Path('/proc')/str(data['host_pid'])/'root'/str(ROOT/'control-marker').lstrip('/'),os.O_RDONLY)
    checks['private_pid_namespace']=os.readlink('/proc/self/ns/pid')!=data['pid_namespace']
    checks['private_net_namespace']=os.readlink('/proc/self/ns/net')!=data['net_namespace']
    environment=dict(os.environ)
    valid_environment,tool_context=environment_observation(environment)
    checks['fixed_environment']=valid_environment
    leaked=[]
    for fd in range(64):
        try:info=os.fstat(fd)
        except OSError:continue
        if [info.st_dev,info.st_ino] in data['control_fd_identities']:leaked.append(fd)
    checks['no_inherited_control_fd']=not leaked
    save_diagnostic(network_diagnostic,environment_diagnostics(environment))
    # A known owned descendant deliberately remains writing until cgroup.kill.
    # Root child and descendant are both inside the original test cgroup.
    pid=os.fork()
    if pid==0:
        for number in range(600):
            temporary=WORK/'late-marker.pending'
            temporary.write_bytes(str(number).encode());os.replace(temporary,WORK/'late-marker')
            time.sleep(.05)
        os._exit(0)
    result={'format':'native-domain-canary-probe/2','checks':checks,
            'pass':all(v is True for v in checks.values()),'writer_forked':pid>0,
            'input_sha256':hashlib.sha256(raw).hexdigest(),'tool_context':tool_context}
    payload=(json.dumps(result,sort_keys=True)+'\n').encode()
    fd=os.open(WORK/'probe-result.pending',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        if os.write(fd,payload)!=len(payload):raise ValueError('partial result')
        os.fsync(fd)
    finally:os.close(fd)
    os.rename(WORK/'probe-result.pending',WORK/'probe-result.json')
    print(payload.decode(),end='',flush=True)
    time.sleep(35)
    return 3  # Outer stop must happen first; natural return is not the stop test.


if __name__=='__main__':raise SystemExit(main())
