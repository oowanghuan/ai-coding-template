"""Only exclusive copies of an independently reviewed fixed stage; no execution."""
from pathlib import Path
from datetime import datetime, timezone
import os,stat,json,hashlib,sys,fcntl
R=Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence')
A=R/'linux-prepare-case-admission-20261207/runtime'
D=R/'linux-quality-recorder-domain-20261207'
P=R/'linux-quality-recorder-20261207';T=P/'T'
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def read(p):
 assert p.resolve()==p and all(not q.is_symlink() for q in (p,*p.parents))
 s=p.stat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and s.st_size<=32*1024*1024
 b=p.read_bytes();a=p.stat();assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns);return b
def sync(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);os.fsync(fd);os.close(fd)
def new(p,b):
 assert p.parent.resolve()==p.parent
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 sync(p.parent)
def snapshot():return {str(p.relative_to(T)):sha(read(p)) for p in T.rglob('*') if p.is_file()}
def main():
 assert len(sys.argv)==3 and sys.argv[1] in ['handoff','aggregate','gate'] and len(sys.argv[2])==64
 phase,pin=sys.argv[1:];source=A/'staged'/phase;target=D/'stages'/phase
 review=read(A/'phase-reviews'/(phase+'-execution.json'));assert sha(review)==pin
 rv=json.loads(review);assert rv['reviewer']=='/root/independent_issue15' and rv['decision']=='GO_FIXED_STAGE_AND_EXECUTION_ONCE' and rv['phase']==phase and rv['promotion_script_sha256']==sha(read(A/'promote-stage.py'))
 manifest=read(source/'stage-manifest.json');assert sha(manifest)==rv['stage_manifest_sha256'];m=json.loads(manifest)
 assert m['phase']==phase and m['logical_base']==str(P) and m['run_id']=='linux-document-retained-20261207'
 complete=json.loads(read(source/'packaging-complete.json'));assert complete['stage_manifest_sha256']==sha(manifest)
 assert m['format']=='linux-quality-postprocess-stage/1' and len(m['files'])<=512
 lock=os.open(D/'control.lock',os.O_RDONLY|os.O_NOFOLLOW)
 try:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  before=read(D/'operation.json');assert sha(before)==rv['current_operation_sha256']
  current=snapshot();assert current==rv['T_snapshot']
  prep=json.loads(read(T/'preparation.json'));assert prep['expires_at']==rv['original_expires_at']
  created=datetime.fromisoformat(prep['created_at']);expires=datetime.fromisoformat(prep['expires_at'])
  assert created.tzinfo is not None and expires.tzinfo is not None and 0<(expires-created).total_seconds()<=900 and created<=datetime.now(timezone.utc)<expires
  op=json.loads(before);assert not op['unknown'] and phase not in op['phases'] and 'retire' not in op['phases']
  assert not target.exists() and not target.is_symlink() and (D/'stages').resolve()==D/'stages'
  payload={};total=0
  for name,v in m['files'].items():
   p=Path(name);assert p.is_absolute() and '..' not in p.parts and (Path('/input') in p.parents or T in p.parents)
   if T in p.parents:assert current[str(p.relative_to(T))]==v['sha256']
   b=read(source/'payload'/name[1:]);assert len(b)==v['size'] and sha(b)==v['sha256'];payload[name]=b;total+=len(b)
  assert total<=96*1024*1024
  assert {str(p.relative_to(source/'payload')) for p in (source/'payload').rglob('*') if p.is_file()}=={n[1:] for n in payload}
  assert {str(T/n) for n in current}=={n for n in payload if T in Path(n).parents}
  intent=A/('stage-promotion-'+phase+'-intent.json');result=A/('stage-promotion-'+phase+'-result.json');assert not intent.exists() and not result.exists()
  assert datetime.now(timezone.utc)<expires
  new(intent,canonical({'state':'intent','phase':phase,'review_sha256':pin,'stage_manifest_sha256':sha(manifest),'source':str(source),'destination':str(target),'files':m['files']}))
  target.mkdir();sync(target.parent)
  for name,b in payload.items():
   dest=target/'payload'/name[1:];dest.parent.mkdir(parents=True,exist_ok=True);new(dest,b)
  for root,dirs,files in os.walk(target,topdown=False):sync(Path(root))
  new(target/'stage-manifest.json',manifest)
  assert snapshot()==current and read(D/'operation.json')==before
  for name,b in payload.items():assert read(target/'payload'/name[1:])==b
  assert datetime.now(timezone.utc)<expires
  value={'state':'copied_not_executed','phase':phase,'stage_manifest_sha256':sha(manifest),'files':len(payload),'review_sha256':pin};new(result,canonical(value));print(json.dumps(value))
 finally:os.close(lock)
if __name__=='__main__':main()
