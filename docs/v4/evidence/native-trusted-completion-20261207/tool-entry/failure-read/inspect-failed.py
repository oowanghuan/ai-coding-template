"""Fixed original failed tool-entry observation; read-only, no repair or retry.

Only fixed systemctl show is executed. Cache/SQLite files are lstat-only; no
credential, environment, command line, directory enumeration or database read.
The external reviewed sender pins these stdin bytes before a single invocation.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import selectors
import stat
import subprocess
import sys
import time

BASE=Path('/home/ubuntu/.local/state/v4-setup/native-tool-entry-canary-20261207')
UNIT='v4-native-tool-entry-20261207.service'
GROUP=Path('/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice')/UNIT
HOME=BASE/'case/workspace/home/.codex'
SYSTEMCTL='/usr/bin/systemctl'
SYSTEMCTL_SHA='6394f5e8df92878184de9d4dfb7ac242471cb09daf89d23be4e81ae17e9c03b2'
ENV={'HOME':'/home/ubuntu','PATH':'/usr/bin:/bin','LANG':'C.UTF-8',
     'XDG_RUNTIME_DIR':'/run/user/1000','DBUS_SESSION_BUS_ADDRESS':'unix:path=/run/user/1000/bus'}
PROPERTIES=('LoadState','ActiveState','SubState','InvocationID','MainPID','ControlGroup',
            'Result','ExecMainCode','ExecMainStatus','ExecMainStartTimestampMonotonic','ExecMainExitTimestampMonotonic')
EXPECTED={'unit':UNIT,'invocation_id':'89cf99588b474791a31efe6d25541be4',
          'main_pid':14236,'main_start_ticks':8439363,'group_identity':{'device':30,'inode':21311},
          'child_pid':14239,'child_start_ticks':8439396,'child_identity':{'device':30,'inode':21443},
          'supervisor_identity':{'device':30,'inode':21355},'child_wait_status':153}
DBS=('state_5.sqlite','logs_2.sqlite','goals_1.sqlite','memories_1.sqlite',
     'queue_1.sqlite','thread_history_1.sqlite','memories_v2_1.sqlite')
CACHE_FILES=tuple(HOME/(n+suffix) for n in DBS for suffix in ('','-wal','-shm','-journal'))+(HOME/'models_cache.json',)


def require(value):
    if not value:raise ValueError('fixed observation contract')


def chain(path):
    # No links in any ancestor; an absent ancestor returns absence, never search.
    for parent in reversed(path.parents):
        s=parent.lstat()
        require(stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode))


def meta(path):
    try:
        chain(path);s=path.lstat()
        return dict(state='symlink_refused' if stat.S_ISLNK(s.st_mode) else 'present',
            device=s.st_dev,inode=s.st_ino,uid=s.st_uid,mode=stat.S_IMODE(s.st_mode),
            kind='directory' if stat.S_ISDIR(s.st_mode) else 'regular' if stat.S_ISREG(s.st_mode) else 'other',
            size=s.st_size,nlink=s.st_nlink,mtime_ns=s.st_mtime_ns)
    except FileNotFoundError:return dict(state='absent')
    except BaseException as error:return dict(state='unverified',error_type=type(error).__name__)


def read_fixed(path,maximum):
    chain(path);before=path.lstat();require(stat.S_ISREG(before.st_mode))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        opened=os.fstat(fd);require((opened.st_dev,opened.st_ino)==(before.st_dev,before.st_ino))
        raw=bytearray()
        while len(raw)<=maximum:
            part=os.read(fd,min(65536,maximum+1-len(raw)))
            if not part:break
            raw.extend(part)
        require(len(raw)<=maximum)
        after=path.lstat();require((after.st_dev,after.st_ino)==(before.st_dev,before.st_ino))
        return bytes(raw)
    finally:os.close(fd)


def raw_record(raw):return dict(base64=base64.b64encode(raw).decode(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def show():
    require(hashlib.sha256(read_fixed(Path(SYSTEMCTL),4*1024*1024)).hexdigest()==SYSTEMCTL_SHA)
    argv=[SYSTEMCTL,'--user','--no-pager','show',UNIT,'--property='+','.join(PROPERTIES)]
    proc=None;out=bytearray();err=bytearray();eof=set();errors=[];code=None
    end=time.monotonic()+5
    try:
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=ENV,close_fds=True)
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout,selectors.EVENT_READ,('stdout',out));sel.register(proc.stderr,selectors.EVENT_READ,('stderr',err))
            while sel.get_map():
                require(time.monotonic()<end)
                for key,_ in sel.select(min(.1,max(0,end-time.monotonic()))):
                    name,buf=key.data;part=os.read(key.fileobj.fileno(),min(4096,16385-len(buf)))
                    if not part:eof.add(name);sel.unregister(key.fileobj)
                    else:buf.extend(part);require(len(buf)<=16384)
            code=proc.wait(timeout=max(.001,end-time.monotonic()))
    except BaseException as error:errors.append(type(error).__name__)
    finally:
        if proc is not None:
            try:
                if proc.poll() is None:proc.kill()  # Own read-only client only, never unit/PID targets.
            except BaseException as error:errors.append(type(error).__name__)
            try:proc.wait(timeout=1)
            except BaseException as error:errors.append(type(error).__name__)
            for stream in (proc.stdout,proc.stderr):
                try:stream.close()
                except BaseException as error:errors.append(type(error).__name__)
    return dict(argv=argv,exit_code=code,stdout=raw_record(bytes(out)),stderr=raw_record(bytes(err)),
        complete=not errors and eof=={'stdout','stderr'},errors=errors,
        stdout_eof='stdout' in eof,stderr_eof='stderr' in eof,
        output_limit_bytes=16384,limit_exceeded=len(out)>16384 or len(err)>16384)


def same_directory(path,fd,original):
    opened=os.fstat(fd);current=path.lstat()
    require(stat.S_ISDIR(opened.st_mode) and stat.S_ISDIR(current.st_mode)
        and (opened.st_dev,opened.st_ino)==original
        and (current.st_dev,current.st_ino)==original)


def read_at(directory,name,maximum):
    require(name in ('stat','cgroup','cgroup.events','cgroup.procs'))
    before=os.stat(name,dir_fd=directory,follow_symlinks=False)
    require(stat.S_ISREG(before.st_mode))
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=directory)
    try:
        opened=os.fstat(fd);require((opened.st_dev,opened.st_ino)==(before.st_dev,before.st_ino))
        raw=bytearray()
        while len(raw)<=maximum:
            part=os.read(fd,min(4096,maximum+1-len(raw)))
            if not part:break
            raw.extend(part)
        require(len(raw)<=maximum)
        after=os.stat(name,dir_fd=directory,follow_symlinks=False)
        require((after.st_dev,after.st_ino)==(before.st_dev,before.st_ino))
        return bytes(raw)
    finally:os.close(fd)


def start_ticks(raw,pid):
    require(raw.split(b' ',1)[0]==str(pid).encode() and b')' in raw)
    tail=raw[raw.rfind(b')')+2:].split()
    require(len(tail)>19)
    return int(tail[19])


def pid_observation(pid,ticks):
    path=Path('/proc')/str(pid);result={'metadata':meta(path),'expected_start_ticks':ticks};directory=None
    if result['metadata']['state']!='present':return result
    try:
        chain(path);identity=(result['metadata']['device'],result['metadata']['inode'])
        directory=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
        same_directory(path,directory,identity)
        before=start_ticks(read_at(directory,'stat',4096),pid)
        result['start_ticks']=before;result['original_identity_matches']=before==ticks
        if before==ticks:
            raw=read_at(directory,'cgroup',4096)
            after=start_ticks(read_at(directory,'stat',4096),pid)
            require(after==before==ticks)
            same_directory(path,directory,identity)
            result['cgroup']=raw_record(raw);result['generation_bracket_verified']=True
        else:same_directory(path,directory,identity)
    except BaseException as error:
        result.update(state='unverified',original_identity_matches=False,error_type=type(error).__name__)
        result.pop('cgroup',None);result.pop('generation_bracket_verified',None)
    finally:
        if directory is not None:
            try:os.close(directory)
            except BaseException as error:result.update(state='unverified',close_error=type(error).__name__)
    return result


def group_observation(path,expected):
    info=meta(path);result={'metadata':info,'expected_identity':expected};directory=None
    if info['state']!='present':return result
    result['original_identity_matches']=info['device']==expected['device'] and info['inode']==expected['inode']
    if not result['original_identity_matches']:return result
    try:
        chain(path);identity=(expected['device'],expected['inode'])
        directory=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
        same_directory(path,directory,identity)
        files={name:raw_record(read_at(directory,name,4096)) for name in ('cgroup.events','cgroup.procs')}
        same_directory(path,directory,identity)
        result['files']=files;result['generation_bracket_verified']=True
    except BaseException as error:
        result.update(state='unverified',original_identity_matches=False,error_type=type(error).__name__)
        result.pop('files',None);result.pop('generation_bracket_verified',None)
    finally:
        if directory is not None:
            try:os.close(directory)
            except BaseException as error:result.update(state='unverified',close_error=type(error).__name__)
    return result


def main():
    require(sys.argv==['-'] and sys.platform=='linux' and sys.executable=='/usr/bin/python3.14'
            and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
            and os.getuid()==os.geteuid()==1000)
    report={'format':'native-tool-entry-failure-read/1','expected_original':EXPECTED,
        'ordinary_effects':False,'retry_performed':False,'repair_performed':False,
        'cache_content_read':False,'directory_enumeration':False,'stop_confirmed':False,
        'canary_pass':False,'classification':'original_failed_observation_only'}
    report['paths']={str(p):meta(p) for p in (BASE,BASE/'case',BASE/'case/workspace',HOME,BASE.parent/'native-tool-entry-canary-20261207.intent.json')}
    report['unit_show']=show()
    report['groups']={str(GROUP):group_observation(GROUP,EXPECTED['group_identity']),
        str(GROUP/'active'):group_observation(GROUP/'active',EXPECTED['child_identity']),
        str(GROUP/'supervisor'):group_observation(GROUP/'supervisor',EXPECTED['supervisor_identity']),
        str(GROUP/'peer'):{'metadata':meta(GROUP/'peer')}}
    report['pids']={str(EXPECTED['main_pid']):pid_observation(EXPECTED['main_pid'],EXPECTED['main_start_ticks']),
        str(EXPECTED['child_pid']):pid_observation(EXPECTED['child_pid'],EXPECTED['child_start_ticks'])}
    report['cache_metadata']={str(p):meta(p) for p in CACHE_FILES}
    raw=json.dumps(report,sort_keys=True,separators=(',',':'),allow_nan=False)
    require(len(raw.encode())<=128*1024);print(raw,flush=True)
    return 0 if report['unit_show']['complete'] else 2


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps({'format':'native-tool-entry-failure-read-error/1','error_type':type(error).__name__,'canary_pass':False}),flush=True)
        raise SystemExit(2)
