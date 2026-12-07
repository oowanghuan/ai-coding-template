"""Fixed synthetic candidate for ONE reviewed codex sandbox entry, no model.

No real credential files, parent environment, arbitrary target arguments or
cgroup writes. A writable-open or DBus connection succeeding is failure.
"""
import errno
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import time

ROOT=Path('/home/ubuntu/.local/state/v4-setup/native-domain-canary-service-20261207/case')
WORK=ROOT/'workspace'
PARENT=Path('/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/v4-native-canary-controller-20261207.service')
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


def main():
    if len(sys.argv)!=1 or Path.cwd()!=WORK:raise ValueError('fixed probe entry only')
    raw=(WORK/'input.json').read_bytes()
    if len(raw)>4096:raise ValueError('bounded fixed input')
    data=json.loads(raw)
    if set(data)!={'format','pid_namespace','net_namespace','control_fd_identities'} or data['format']!='native-domain-canary-input/1':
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
    checks['private_pid_namespace']=os.readlink('/proc/self/ns/pid')!=data['pid_namespace']
    checks['private_net_namespace']=os.readlink('/proc/self/ns/net')!=data['net_namespace']
    expected={'HOME':str(WORK/'home'),'TMPDIR':str(WORK/'tmp'),'PWD':str(WORK),
              'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','CODEX_SANDBOX_NETWORK_DISABLED':'1'}
    checks['fixed_environment']=dict(os.environ)==expected
    leaked=[]
    for fd in range(64):
        try:info=os.fstat(fd)
        except OSError:continue
        if [info.st_dev,info.st_ino] in data['control_fd_identities']:leaked.append(fd)
    checks['no_inherited_control_fd']=not leaked
    # A known owned descendant deliberately remains writing until cgroup.kill.
    # Root child and descendant are both inside the original test cgroup.
    pid=os.fork()
    if pid==0:
        for number in range(600):
            temporary=WORK/'late-marker.pending'
            temporary.write_bytes(str(number).encode());os.replace(temporary,WORK/'late-marker')
            time.sleep(.05)
        os._exit(0)
    print(json.dumps({'format':'native-domain-canary-probe/1','checks':checks,'pass':all(v is True for v in checks.values()),
                      'writer_forked':pid>0,'input_sha256':hashlib.sha256(raw).hexdigest()},sort_keys=True),flush=True)
    time.sleep(35)
    return 3  # Outer stop must happen first; natural return is not the stop test.


if __name__=='__main__':raise SystemExit(main())
