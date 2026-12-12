"""Foreground fixed copy only; no candidate import, subprocess or activation."""
from pathlib import Path
import json,hashlib,os,fcntl,stat
ROOT=Path('<ACCOUNT_HOME>/.codex/v4-project-lead')
AUDIT=ROOT/'wp303-evidence/linux-docker-absence-20261207/bootstrap-runtime'
PIN='3ff2ef05ee98aa8262b522da167c16d5976e7f997d2cc1fa8c832f3b6ca85a21'
JOURNAL=AUDIT/'installation.json'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def save(value):
    tmp=JOURNAL.with_name('installation.json.pending')
    with tmp.open('x') as f:json.dump(value,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    os.replace(tmp,JOURNAL)
    fd=os.open(str(AUDIT),os.O_RDONLY);os.fsync(fd);os.close(fd)
def sync(path):
    fd=os.open(str(path),os.O_RDONLY);os.fsync(fd);os.close(fd)
with (ROOT/'poll.lock').open('a+') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    raw=(AUDIT/'HOST-COPY-MANIFEST.json').read_bytes();assert digest(raw)==PIN
    plan=json.loads(raw);assert not JOURNAL.exists() and not JOURNAL.with_name('installation.json.pending').exists()
    review=json.loads((AUDIT/'copy-admission.json').read_text())
    assert review['decision']=='GO' and review['host_copy_manifest_sha256']==PIN and review['reviewer']=='/root/independent_issue15'
    for row in plan['directories']:
        p=Path(row['path']);assert not p.exists() and not p.is_symlink() and p.resolve()==p
    for row in plan['files']:
        src=Path(row['source_private']);dst=Path(row['destination']);assert src.resolve()==src and src.stat().st_nlink==1
        assert not dst.exists() and not dst.is_symlink() and dst.resolve()==dst
        assert digest(src.read_bytes())==row['sha256'] and src.stat().st_size==row['bytes']
    extra=plan['empty_configuration_file'];assert not Path(extra['destination']).exists()
    journal={'format':'fixed-bootstrap-install-observation/1','manifest_sha256':PIN,'copy_admission_sha256':digest((AUDIT/'copy-admission.json').read_bytes()),'state':'intent','operations':[],'candidate_imports':0,'activation_created':False}
    save(journal)
    try:
        for row in plan['directories']:
            p=Path(row['path']);op={'kind':'mkdir','path':str(p),'state':'intent'};journal['operations'].append(op);save(journal)
            p.mkdir(mode=0o700);sync(p.parent);op.update(state='observed',mode=oct(stat.S_IMODE(p.stat().st_mode)));assert op['mode']=='0o700';save(journal)
        for row in plan['files']+[dict(extra,source_private=None)]:
            p=Path(row['destination']);raw=Path(row['source_private']).read_bytes() if row['source_private'] else row['content'].encode()
            assert digest(raw)==row['sha256'];op={'kind':'exclusive-copy','path':str(p),'state':'intent','expected_sha256':row['sha256']};journal['operations'].append(op);save(journal)
            with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
            sync(p.parent);op.update(state='observed',actual_sha256=digest(p.read_bytes()),mode=oct(stat.S_IMODE(p.stat().st_mode)),nlink=p.stat().st_nlink)
            assert op['actual_sha256']==op['expected_sha256'] and op['mode']=='0o600' and op['nlink']==1;save(journal)
        journal['state']='complete';save(journal)
    except BaseException as error:
        journal['state']='unknown';journal['error_type']=type(error).__name__;save(journal);raise
print(json.dumps({'copy_state':'complete','operations':len(journal['operations']),'candidate_imports':0,'activation_created':False}))
