"""Fixed readonly metadata for the original Ubuntu product installation.

No package imports, installation, subprocess, credentials, listener or writes.
Absence is an observation, never installation or execution admission.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

ROOTS = ('/usr/lib/python3/dist-packages',
         '/usr/local/lib/python3.14/dist-packages',
         '/usr/local/lib/python3.14/site-packages',
         '/home/ubuntu/.local/lib/python3.14/site-packages')
NAMES = ('jsonschema', 'jsonschema_specifications', 'referencing', 'rpds',
         'attrs', 'attr', 'typing_extensions.py')
BASE = Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-20261207')

def parent_fd(path):
    if not path.is_absolute() or '..' in path.parts:raise ValueError('fixed absolute path')
    fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for part in path.parent.parts[1:]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            os.close(fd);fd=child
        result=fd;fd=None
        return result
    finally:
        if fd is not None:os.close(fd)

def info(path):
    parent=None
    try:
        parent=parent_fd(path)
        s=os.stat(path.name,dir_fd=parent,follow_symlinks=False)
    except FileNotFoundError:
        return {'state':'absent_unverified'}
    finally:
        if parent is not None:os.close(parent)
    return {'state':'observed','mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,
            'device':s.st_dev,'inode':s.st_ino,'size':s.st_size,
            'directory':stat.S_ISDIR(s.st_mode),'regular':stat.S_ISREG(s.st_mode),
            'symlink':stat.S_ISLNK(s.st_mode)}

def regular_hash(path, expected_parent=None):
    parent=parent_fd(path);fd=None
    try:
        before_parent=os.fstat(parent)
        if expected_parent is not None and (before_parent.st_dev,before_parent.st_ino)!=expected_parent:
            raise ValueError('dependency directory changed')
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size>32*1024*1024:
            raise ValueError('bounded regular dependency required')
        h=hashlib.sha256();total=0
        while True:
            block=os.read(fd,65536)
            if not block:break
            total+=len(block)
            if total>32*1024*1024:raise ValueError('dependency changed')
            h.update(block)
        after=os.fstat(fd)
        current=os.stat(path.name,dir_fd=parent,follow_symlinks=False)
        keys=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode)
        if keys(st)!=keys(after) or keys(after)!=keys(current):
            raise ValueError('dependency changed')
        check=parent_fd(path)
        try:
            current_parent=os.fstat(check)
            if (current_parent.st_dev,current_parent.st_ino)!=(before_parent.st_dev,before_parent.st_ino):
                raise ValueError('dependency directory moved')
        finally:os.close(check)
        return h.hexdigest()
    finally:
        if fd is not None:os.close(fd)
        os.close(parent)

def main():
    if sys.platform!='linux' or os.getuid()!=1000 or len(sys.argv)!=1:
        raise ValueError('fixed node only')
    result={'format':'native-product-dependency-read/1','uid':os.getuid(),
            'python':sys.version,'executable':sys.executable,
            'python_sha256':regular_hash(Path('/usr/bin/python3.14')),
            'base':info(BASE),'installation':info(BASE/'installation'),
            'packages':{},'imports_attempted':False,'writes_requested':False}
    total_extensions=0
    for root in ROOTS:
        folder=Path(root);row={'root':info(folder),'entries':{}}
        if row['root'].get('directory'):
            for name in NAMES:row['entries'][name]=info(folder/name)
            rpds=folder/'rpds'
            if row['entries']['rpds'].get('directory'):
                # Fixed module native extensions only; no recursive site scan.
                parent=parent_fd(rpds);fd=None
                try:
                    fd=os.open(rpds.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
                    st=os.fstat(fd);identity=(st.st_dev,st.st_ino);candidates=[]
                    with os.scandir(fd) as entries:
                        for index,entry in enumerate(entries):
                            if index>=64:raise ValueError('unexpected rpds scope')
                            if entry.name.startswith('rpds') and entry.name.endswith('.so'):
                                candidates.append(entry.name)
                    total_extensions+=len(candidates)
                    if total_extensions>4:raise ValueError('unexpected rpds extensions')
                    row['rpds_extensions']={name:{'file':info(rpds/name),'sha256':regular_hash(rpds/name,identity)} for name in candidates}
                    current=os.stat(rpds.name,dir_fd=parent,follow_symlinks=False)
                    if (current.st_dev,current.st_ino)!=identity:raise ValueError('rpds directory changed')
                finally:
                    if fd is not None:os.close(fd)
                    os.close(parent)
        result['packages'][root]=row
    raw=json.dumps(result,sort_keys=True)
    if len(raw.encode())>16384:raise ValueError('bounded metadata')
    print(raw)

if __name__=='__main__':main()
