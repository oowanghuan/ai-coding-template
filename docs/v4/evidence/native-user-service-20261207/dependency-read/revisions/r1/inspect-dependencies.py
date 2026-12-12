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

def info(path):
    try:
        s=path.lstat()
    except FileNotFoundError:
        return {'state':'absent_unverified'}
    return {'state':'observed','mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,
            'device':s.st_dev,'inode':s.st_ino,'size':s.st_size,
            'directory':stat.S_ISDIR(s.st_mode),'regular':stat.S_ISREG(s.st_mode),
            'symlink':stat.S_ISLNK(s.st_mode)}

def regular_hash(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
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
        if (st.st_size,st.st_mtime_ns,st.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError('dependency changed')
        return h.hexdigest()
    finally:os.close(fd)

def main():
    if sys.platform!='linux' or os.getuid()!=1000 or len(sys.argv)!=1:
        raise ValueError('fixed node only')
    result={'format':'native-product-dependency-read/1','uid':os.getuid(),
            'python':sys.version,'executable':sys.executable,
            'python_sha256':regular_hash(Path('/usr/bin/python3.14')),
            'base':info(BASE),'installation':info(BASE/'installation'),
            'packages':{},'imports_attempted':False,'writes_requested':False}
    for root in ROOTS:
        folder=Path(root);row={'root':info(folder),'entries':{}}
        if row['root'].get('directory'):
            for name in NAMES:row['entries'][name]=info(folder/name)
            rpds=folder/'rpds'
            if row['entries']['rpds'].get('directory'):
                # Fixed module native extensions only; no recursive site scan.
                candidates=[]
                with os.scandir(rpds) as entries:
                    for index,entry in enumerate(entries):
                        if index>=64:raise ValueError('unexpected rpds scope')
                        if entry.name.startswith('rpds') and entry.name.endswith('.so'):
                            candidates.append(entry.name)
                if len(candidates)>4:raise ValueError('unexpected rpds extensions')
                row['rpds_extensions']={name:{'file':info(rpds/name),'sha256':regular_hash(rpds/name)} for name in candidates}
        result['packages'][root]=row
    raw=json.dumps(result,sort_keys=True)
    if len(raw.encode())>16384:raise ValueError('bounded metadata')
    print(raw)

if __name__=='__main__':main()
