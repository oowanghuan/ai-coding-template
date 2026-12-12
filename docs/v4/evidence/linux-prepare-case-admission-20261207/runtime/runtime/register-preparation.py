"""Fixed data registration only; independent exact review required before use.

No candidate imports, subprocesses, daemon access or execution. This writes the
one original preparation window once. A partial write is retained, never retried.
"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib, json, os, stat, sys

ROOT=Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence')
AUDIT=ROOT/'linux-prepare-case-admission-20261207/runtime'
FROZEN=ROOT/'linux-prepare-case-admission-20261207/candidate'
DOMAIN=ROOT/'linux-quality-recorder-domain-20261207'
PRODUCT=ROOT/'linux-quality-recorder-20261207'
T=PRODUCT/'T'
REVIEW=AUDIT/'independent/prepare-review.json'
PINS={'controller.py':'d7d270d5fce7c5c247a9d418294d616f90e5e714cb8eba91227775c08c7ff6d3',
 'recorder.py':'49f6d5700f7ee6983b8c642ba32bdc85e64543278fe2d35e62f990cb55179b54',
 'collector.py':'969437438b674684904893fd81e459ba7a4f91c80d095c1366d4e0169cf6101c',
 'linux_contract.py':'8ae0783dc3d916c1db39876fc79b62b2da08e3b0d1f12c0618907eb04736bc13'}

def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def read(p):
 assert p.resolve()==p and all(not q.is_symlink() for q in (p,*p.parents))
 s=p.stat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and s.st_size<4*1024*1024
 b=p.read_bytes();after=p.stat();assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns);return b
def create(p,b):
 assert p.parent.resolve()==p.parent and not p.exists() and not p.is_symlink()
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)

def main():
 assert len(sys.argv)==2 and len(sys.argv[1])==64
 review=read(REVIEW);assert sha(review)==sys.argv[1]
 data=json.loads(review);assert data['phase']=='prepare' and data['reviewer']=='/root/independent_issue15' and data['decision']=='GO_PREPARE_RUNTIME'
 assert sha(read(DOMAIN/'control-input.json'))=='608101d8b894ec19639200bfee076bc0d5f6db55b676d32169d0aa12bdb45ddb'
 assert sha(read(DOMAIN/'control-review.json'))=='8602c735d88bfaade22d4af2d7ee33892ed0e6fed179aa821a67466dbe032d3a'
 assert sha(read(DOMAIN/'operation.json'))=='d7f04376decd2644aab17ae6e04e03691aa4db9ca291138ce3be3520e6b2a315'
 binding=read(FROZEN/'SOURCE-BINDING.json');assert sha(binding)=='b7376edb6b056b301c44b3636d6c47a2196fadc0839224221a8389c78cfd28d6'
 originals=json.loads(binding)['actual_bootstrap_outputs'];assert len(originals)==11
 expected={name:v['sha256'] for name,v in originals.items()}
 assert {str(p.relative_to(FROZEN/'bootstrap-outputs')) for p in (FROZEN/'bootstrap-outputs').rglob('*') if p.is_file()}==set(expected)
 for name,value in originals.items():
  raw=read(FROZEN/'bootstrap-outputs'/name);assert len(raw)==value['bytes'] and sha(raw)==value['sha256']
 expected.update(PINS)
 observed={str(p.relative_to(T)):sha(read(p)) for p in T.rglob('*') if p.is_file()}
 assert observed==expected and sha(read(PRODUCT/'recorder.py'))==PINS['recorder.py']
 for p in [T/'preparation.json',T/'prepare-review.json',T/'preparation',AUDIT/'prepare-registration-intent.json',AUDIT/'prepare-registration-result.json']:assert not p.exists() and not p.is_symlink()
 template=read(FROZEN/'templates/preparation.json');assert sha(template)=='c1aee42676eb5cfaff55c1b56faf3af3366639ff353917cb528f1f88326a8d7b'
 value=json.loads(template)
 value['format']='linux-document-recorder-preparation/1';value['prepare_review_sha256']=sha(review)
 now=datetime.now(timezone.utc);value['created_at']=now.isoformat();value['expires_at']=(now+timedelta(seconds=900)).isoformat()
 raw=canonical(value)
 create(AUDIT/'prepare-registration-intent.json',canonical({'state':'intent','review_sha256':sha(review),'preparation_sha256':sha(raw),'preparation':value,'original_operation_sha256':'d7f04376decd2644aab17ae6e04e03691aa4db9ca291138ce3be3520e6b2a315'}))
 create(T/'prepare-review.json',review);create(T/'preparation.json',raw)
 result={'state':'registered_not_executed','review_sha256':sha(review),'preparation_sha256':sha(raw),'created_at':value['created_at'],'expires_at':value['expires_at']}
 create(AUDIT/'prepare-registration-result.json',canonical(result));print(json.dumps(result))

if __name__=='__main__':main()
