"""Fixed read-only namespace-policy metadata; does not create namespaces or read logs."""
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time
from datetime import datetime,timezone
FILES=(
 ('/etc/apparmor.d/bwrap-userns-restrict',65536,'profile'),
 ('/etc/apparmor.d/bwrap',65536,'profile'),
 ('/etc/apparmor.d/local/bwrap-userns-restrict',65536,'profile'),
 ('/etc/apparmor.d/local/unpriv_bwrap',65536,'profile'),
 ('/sys/module/apparmor/parameters/enabled',4096,'value'),
 ('/proc/sys/kernel/apparmor_restrict_unprivileged_userns',4096,'value'),
 ('/proc/sys/kernel/unprivileged_userns_clone',4096,'value'),
 ('/proc/sys/user/max_user_namespaces',4096,'value'),
 ('/sys/kernel/security/apparmor/profiles',524288,'loaded_profiles'))

def require(v):
    if not v:raise ValueError('fixed readonly metadata invariant')
def identity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def inode(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_uid)
def parent(path):
    fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC);current=Path('/')
    try:
        for part in path.parent.parts[1:]:
            require(part not in ('','.','..'));current/=part
            nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd);os.close(fd);fd=nxt
            st=os.fstat(fd);require(st.st_uid==0 and not st.st_mode&0o022 and inode(st)==inode(current.lstat()))
        return fd
    except BaseException:os.close(fd);raise

def observe(name,limit,kind,end):
    path=Path(name);fd=parent(path)
    try:
        f=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
        try:
            before=os.fstat(f);require(stat.S_ISREG(before.st_mode) and before.st_uid==0 and not before.st_mode&0o022 and before.st_size<=limit)
            raw=bytearray()
            while len(raw)<=limit:
                if time.monotonic()>=end:raise TimeoutError('fixed readonly deadline')
                data=os.read(f,min(65536,limit+1-len(raw)))
                if not data:break
                raw.extend(data)
            require(len(raw)<=limit and identity(before)==identity(os.fstat(f))==identity(os.stat(path.name,dir_fd=fd,follow_symlinks=False)))
            require(inode(os.fstat(fd))==inode(path.parent.lstat()))
            row={'state':'observed','kind':kind,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'identity':list(identity(before))}
            if kind=='loaded_profiles':
                lines=raw.decode('utf-8','strict').splitlines();row['matching_lines']=[line for line in lines if line.startswith(('bwrap (','bwrap//','unpriv_bwrap (','unpriv_bwrap//'))]
                row['all_profile_names_exported']=False
            else:row['base64']=base64.b64encode(raw).decode()
            return row
        finally:os.close(f)
    finally:os.close(fd)

def main():
    require(len(sys.argv)==1 and sys.platform=='linux' and os.getuid()==os.geteuid()==1000 and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode)
    end=time.monotonic()+30
    result={'format':'fixed-checker-namespace-policy-observation/1','started_at':datetime.now(timezone.utc).isoformat(),'observations':{},'observation_loop_complete':False,'original_nested_cause_proven':False,'candidate_execution':False,'namespace_created':False,'permissions_changed':False,'runtime_admission':False,'logs_read':False}
    for path,limit,kind in FILES:
        try:result['observations'][path]=observe(path,limit,kind,end)
        except TimeoutError as exc:result['error_type']=type(exc).__name__;break
        except FileNotFoundError:result['observations'][path]={'state':'absent_unverified','kind':kind}
        except PermissionError:result['observations'][path]={'state':'permission_denied','kind':kind}
        except (OSError,ValueError,UnicodeError) as exc:result['observations'][path]={'state':'unverified','kind':kind,'error_type':type(exc).__name__,'errno':getattr(exc,'errno',None)}
    else:result['observation_loop_complete']=True
    result['finished_at']=datetime.now(timezone.utc).isoformat();raw=json.dumps(result,sort_keys=True,separators=(',',':')).encode();require(len(raw)<524288)
    sys.stdout.buffer.write(raw+b'\n');sys.stdout.buffer.flush();return 0 if result['observation_loop_complete'] else 2
if __name__=='__main__':raise SystemExit(main())
