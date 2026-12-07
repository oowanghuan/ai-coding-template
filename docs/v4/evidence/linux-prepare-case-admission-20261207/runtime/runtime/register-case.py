"""Fixed registration data assembly; exact independent review before each use.

No candidate imports, subprocesses, daemon calls or execution. Each verb writes
only its once-only original registration files and durable audit intent/result.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,os,stat,sys
ROOT=Path('<ACCOUNT_HOME>/.codex/v4-project-lead/wp303-evidence')
AUDIT=ROOT/'linux-prepare-case-admission-20261207/runtime'
FROZEN=ROOT/'linux-prepare-case-admission-20261207/candidate'
DOMAIN=ROOT/'linux-quality-recorder-domain-20261207'
PRODUCT=ROOT/'linux-quality-recorder-20261207';T=PRODUCT/'T'
REVIEW=AUDIT/'independent/record-review.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def read(p):
 assert p.resolve()==p and all(not q.is_symlink() for q in (p,*p.parents))
 s=p.stat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and s.st_size<4*1024*1024
 b=p.read_bytes();a=p.stat();assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns);return b
def create(p,b):
 assert p.parent.resolve()==p.parent and not p.exists() and not p.is_symlink()
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
def main():
 assert len(sys.argv)==3 and sys.argv[1] in ['domain','final'] and len(sys.argv[2])==64
 phase=sys.argv[1];review=read(REVIEW);assert sha(review)==sys.argv[2]
 rv=json.loads(review);assert rv['reviewer']=='/root/independent_issue15' and rv['phase']=='record' and rv['decision']=='GO_RECORD_CONTRACT_PENDING_FINAL_BYTES'
 prep=json.loads(read(T/'preparation.json'));manifest_raw=read(T/'preparation/manifest.json');manifest=json.loads(manifest_raw)
 assert rv['prepare_manifest_sha256']==sha(manifest_raw) and rv['derived_image_sha256']==manifest['image_sha256']
 assert prep['run_id']=='linux-document-retained-20261207' and prep['case_id']=='document-acceptance'
 now=datetime.now(timezone.utc);assert datetime.fromisoformat(prep['created_at'])<=now<datetime.fromisoformat(prep['expires_at'])
 assert (datetime.fromisoformat(prep['expires_at'])-datetime.fromisoformat(prep['created_at'])).total_seconds()<=900
 assert sha(read(DOMAIN/'control-input.json'))=='608101d8b894ec19639200bfee076bc0d5f6db55b676d32169d0aa12bdb45ddb'
 op=json.loads(read(DOMAIN/'operation.json'));assert op['unknown'] is False and op['phases']['prepare']['state']=='complete'
 assert op['phases']['prepare']['input_sha256']==sha(read(T/'preparation.json'))
 assert 'record' not in op['phases'] and 'retire' not in op['phases']
 outputs={}
 if phase=='domain':
  assert 'handoff' not in op['phases']
  template=read(FROZEN/'templates/domain.json');assert sha(template)=='a305c59545541b4c509c39a7cb98163a8ef07732500246d0ba9f57f32b6c9b9f'
  v=json.loads(template);v.update(format='linux-document-domain/2',image_sha256=manifest['image_sha256'],prepare_manifest_sha256=sha(manifest_raw),review_sha256=sha(review))
  outputs={'review.json':review,'domain.json':canon(v)}
 else:
  assert op['phases']['handoff']['state']=='complete' and read(T/'review.json')==review
  planraw=read(T/'plan.json');plan=json.loads(planraw);assert plan['run_id']==prep['run_id'] and plan['trusted_root']==str(T)
  registration=dict(root=str(T),plan_sha256=sha(planraw),collector_sha256=plan['collector_sha256'],wp_id=plan['wp_id'],wp_revision=plan['wp_revision'],subject=plan['subject'])
  trust=canon({'format':'quality-trust/1','runs':{prep['run_id']:registration}})
  template=read(FROZEN/'templates/final-registration.json');assert sha(template)=='8b92de92fc4df0b4c081c2262d4c2be372ffd90e171c1c52f4621f55f18eacec'
  v=json.loads(template);v.update(format='linux-document-recorder-registration/1',prepare_manifest_sha256=sha(manifest_raw),plan_sha256=sha(planraw),domain_sha256=sha(read(T/'domain.json')),review_sha256=sha(review),trust_sha256=sha(trust),created_at=now.isoformat(),expires_at=prep['expires_at'])
  outputs={'trust.json':trust,'final-registration.json':canon(v)}
 for name in outputs:assert not (T/name).exists() and not (T/name).is_symlink()
 intent=AUDIT/(phase+'-registration-intent.json');result=AUDIT/(phase+'-registration-result.json');assert not intent.exists() and not result.exists()
 hashes={name:sha(raw) for name,raw in outputs.items()}
 create(intent,canon({'state':'intent','phase':phase,'review_sha256':sha(review),'original_prepare_sha256':sha(read(T/'preparation.json')),'expires_at':prep['expires_at'],'output_hashes':hashes,'data':{k:json.loads(v) for k,v in outputs.items()}}))
 for name,raw in outputs.items():create(T/name,raw)
 outcome={'state':'registered_not_executed','phase':phase,'output_hashes':hashes,'expires_at':prep['expires_at']};create(result,canon(outcome));print(json.dumps(outcome))
if __name__=='__main__':main()
