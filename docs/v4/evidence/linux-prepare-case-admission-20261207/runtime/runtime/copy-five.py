"""Fixed five-file copy only. SOURCE until independent exact copy admission.

No subprocess, candidate import, permission change, configuration or clock.
Partial copies and original intent are retained; this script has no retry mode.
"""
from pathlib import Path
import fcntl
import hashlib
import json
import os
import re
import stat
import sys

ROOT = Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence')
BASE = ROOT/'linux-prepare-case-admission-20261207/runtime'
DOMAIN = ROOT/'linux-quality-recorder-domain-20261207'
PRODUCT = ROOT/'linux-quality-recorder-20261207'
T = PRODUCT/'T'
PIN = '76fd2fd9f710763055e9c4567ffdf9a356374a553b353e80d10adf118fe45c2d'
JOURNAL = BASE/'host-copy-observation.json'
DESTINATIONS = (PRODUCT/'recorder.py', T/'controller.py', T/'recorder.py', T/'collector.py', T/'linux_contract.py')

def require(value):
    if not value: raise ValueError('fixed copy precondition rejected')

def sha(raw): return hashlib.sha256(raw).hexdigest()

def parse(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            require(key not in out); out[key] = value
        return out
    def bad(value): raise ValueError('nonfinite JSON')
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)

def read(path, limit=4*1024*1024):
    require(path.resolve()==path and not any(p.is_symlink() for p in (path,*path.parents)))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.getuid() and before.st_size<=limit)
        with os.fdopen(os.dup(fd),'rb') as stream: raw=stream.read(limit+1)
        after=os.fstat(fd)
        require(len(raw)<=limit and (before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns))
        return raw
    finally: os.close(fd)

def sync(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)

def save(value):
    pending=JOURNAL.with_suffix('.json.pending')
    data=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
    fd=os.open(pending,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as stream: stream.write(data);stream.flush();os.fsync(stream.fileno())
    os.replace(pending,JOURNAL);sync(BASE)

def snapshot():
    values={};total=0
    for directory,dirs,names in os.walk(T,followlinks=False):
        parent=Path(directory);require(parent.resolve()==parent and len(dirs)+len(names)<=256)
        require(all(not (parent/n).is_symlink() for n in dirs))
        for name in names:
            path=parent/name;raw=read(path,32*1024*1024);total+=len(raw)
            require(total<=96*1024*1024 and len(values)<256)
            values[path.relative_to(T).as_posix()]=sha(raw)
    return values

def main():
    require(Path(__file__).resolve()==BASE/'copy-five.py' and len(sys.argv)==2 and re.fullmatch('[0-9a-f]{64}',sys.argv[1]))
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site)
    raw=read(BASE/'HOST-COPY-MANIFEST.json');require(sha(raw)==PIN);plan=parse(raw)
    reviewraw=read(BASE/'copy-admission.json');require(sha(reviewraw)==sys.argv[1]);review=parse(reviewraw)
    require(review.get('decision')=='GO_FIXED_FIVE_COPY_ONCE' and review.get('reviewer')=='/root/independent_issue15'
        and review.get('manifest_sha256')==PIN and review.get('script_sha256')==sha(read(Path(__file__)))
        and review.get('original_files')==plan['original_files'] and review.get('original_T')==plan['original_T'])
    require(tuple(Path(row['destination']) for row in plan['rows'])==DESTINATIONS and len(plan['rows'])==5)
    require(not JOURNAL.exists() and not JOURNAL.with_suffix('.json.pending').exists())
    # Existing original lock, never a second ownership/broker store.
    lock=os.open(DOMAIN/'control.lock',os.O_RDONLY|os.O_NOFOLLOW)
    try:
        info=os.fstat(lock);require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==os.getuid())
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for path,pin in plan['original_files'].items(): require(sha(read(Path(path)))==pin)
        require(snapshot()==plan['original_T'])
        for name in ('recorder.lock','preparation','records','record-operation.json','record-operation.json.pending'):
            require(not (T/name).exists() and not (T/name).is_symlink())
        require(not (DOMAIN/'operation.json.pending').exists())
        original=parse(read(DOMAIN/'operation.json'))
        require(original['unknown'] is False and set(original['phases'])=={'bootstrap'} and original['phases']['bootstrap']['state']=='complete')
        for phase in ('handoff','aggregate','gate'): require(not (DOMAIN/(phase+'-run')).exists())
        data=[]
        for row in plan['rows']:
            source=Path(row['source']);dest=Path(row['destination'])
            require(source.parent==BASE/'copy-inputs' and dest.parent.is_dir() and dest.resolve()==dest and not dest.exists() and not dest.is_symlink())
            content=read(source);require(sha(content)==row['sha256'] and len(content)==row['bytes']);data.append(content)
        journal=dict(format='fixed-five-copy-observation/1',state='intent',manifest_sha256=PIN,admission_sha256=sys.argv[1],operations=[],candidate_imports=0,window_started=False)
        save(journal)
        try:
            for row,content in zip(plan['rows'],data):
                item=dict(destination=row['destination'],sha256=row['sha256'],state='intent');journal['operations'].append(item);save(journal)
                dest=Path(row['destination'])
                with os.fdopen(os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as stream:
                    stream.write(content);stream.flush();os.fsync(stream.fileno())
                sync(dest.parent);require(read(dest)==content);item['state']='observed';save(journal)
            for path,pin in plan['original_files'].items(): require(sha(read(Path(path)))==pin)
            expected=dict(plan['original_T'])
            expected.update({Path(r['destination']).relative_to(T).as_posix():r['sha256'] for r in plan['rows'] if T in Path(r['destination']).parents})
            require(snapshot()==expected)
            journal['state']='complete';save(journal)
        except BaseException as error:
            journal['state']='unknown';journal['error_type']=type(error).__name__
            try: save(journal)
            except BaseException: pass
            raise
    finally: os.close(lock)
    print(json.dumps({'format':'fixed-five-copy-result/1','state':'complete','copies':5,'candidate_imports':0,'window_started':False}))

if __name__=='__main__': main()
