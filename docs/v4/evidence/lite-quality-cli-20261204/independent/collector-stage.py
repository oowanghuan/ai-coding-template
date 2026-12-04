"""Host stdlib only. Executes only independently pinned existing collector."""
from pathlib import Path
import ast,datetime,hashlib,json,os,shutil,stat,subprocess
ROOT=Path(__file__).resolve().parent
RUN=ROOT/'run-7ssroslw'
PIN='f4ad7874c7dc9415f4dc0d1d26f2d4d095b42ef7580b786152f0886452d9ab6f'
EXPECTED=b'Independent expected document output.\n'
sha=lambda b:hashlib.sha256(b).hexdigest()
canonical=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
now=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):
 p=Path(p)
 if not p.is_absolute() or any(x.is_symlink() for x in (p,*p.parents)):raise ValueError('linked input')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd)
  if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>16*1024*1024:raise ValueError('unsafe input')
  with os.fdopen(os.dup(fd),'rb') as f:data=f.read(16*1024*1024+1)
  if len(data)!=st.st_size:raise ValueError('changed input')
  return data
 finally:os.close(fd)
def parse(raw):
 def pairs(rows):
  d={}
  for k,v in rows:
   if k in d:raise ValueError('duplicate key')
   d[k]=v
  return d
 def invalid(v):raise ValueError('nonfinite number')
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
def write(p,v):p.write_bytes(canonical(v)+b'\n')
result=parse(read(RUN/'T/result.json'));assert result['exit_code']==0 and result['frozen_unchanged'] and result['source_unchanged']
assert result['source_commit']=='fa97be611f81ac6d9752ddc402f5936ddc40ad0f'
control=parse(read(RUN/'T/independent-oracle.json'));assert control['tests'][0]['expected_stdout_sha256']==sha(EXPECTED)
script=ast.parse(read(RUN/'T/source/scripts/run_worker_demo.py'))
checker=next(ast.literal_eval(n.value).encode() for n in script.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='QUALITY_CHECKER' for t in n.targets))
assert sha(read(RUN/'T/source/framework/quality/collector.py'))==PIN
version=subprocess.run(['/usr/bin/python3','--version'],env=dict(PATH='/usr/bin:/bin',HOME=str(ROOT),TMPDIR=str(ROOT)),capture_output=True,check=True,timeout=10).stdout.decode().strip().removeprefix('Python ')
cases=[]
for name in ['positive','negative']:
 base=RUN/'C/independent-bundles'/name;q=base/'quality';plan=parse(read(q/'plan.json'));args=parse(read(base/'helper-input.json'));capture=parse(read(base/'captured-export.json'));binding=parse(read(q/'subject/delivery-binding.json'));artifact=read(q/'subject/artifact.txt')
 assert plan['trusted_root']==str(q) and plan['scratch_root']==str(base/'scratch') and plan['subject_root']==str(q/'subject')
 assert plan['run_id']=='independent-'+name and plan['wp_id']==binding['wp_id']!='WP-B' and plan['wp_revision']==binding['wp_revision']
 assert plan['tests']==control['tests'] and plan['collector_sha256']==PIN and plan['environment']['python_version']==version
 assert plan['entrypoint']=='check.py' and read(q/'subject/check.py')==checker
 assert read(base/'authority-before.json')==read(base/'authority-after.json')
 request=parse(read(base/'quality-request.json'));assert request['format']=='lite-quality-request/1'
 assert request['delivery']==parse(read(base/'export-request.json')) and request['quality']==args
 assert read(base/'quality-request.json')==read(base/'cli/request-1.json')
 exported=parse(read(base/'cli/interaction-0.json'));prepared=parse(read(base/'cli/interaction-1.json'))
 assert exported['exit_code']==prepared['exit_code']==0
 assert prepared['stdout'].encode()==read(q/'plan.json')
 assert exported['request_sha256']==sha(read(base/'cli/request-0.json'))
 assert prepared['request_sha256']==sha(read(base/'cli/request-1.json'))
 assert parse(exported['stdout'])['binding']==binding
 assert parse(exported['stdout'])['engineering_accepted'] is False

 assert capture['binding']==binding and bytes.fromhex(capture['content_hex'])==artifact
 assert args['reviewed']==dict(binding_sha256=sha(read(q/'subject/delivery-binding.json')),capsule_sha256=sha(canonical(args['capsule'])),oracle_sha256=sha(canonical(args['oracle'])),collector_sha256=PIN)
 assert plan['subject']==args['capsule']['subject'] and plan['manifest']==args['capsule']['manifest']
 assert (artifact==EXPECTED)==(name=='positive')
 cases.append((name,q,base/'scratch'))
# Explicit negative existing-Gate regression only: this skipped plan is not a
# helper output. Helper independently refused required skips in A01 above.
skip=ROOT/'host-negative-skipped';skip.mkdir();q=skip/'quality';shutil.copytree(cases[0][1],q);scratch=skip/'scratch';scratch.mkdir()
p=parse(read(q/'plan.json'));p.update(trusted_root=str(q),scratch_root=str(scratch),subject_root=str(q/'subject'),run_id='independent-skipped');p['tests'][0]['skip_reason']='explicit independent negative regression';write(q/'plan.json',p);cases.append(('skipped',q,scratch))
records=[]
for name,q,scratch in cases:
 plan_bytes=read(q/'plan.json');plan=parse(plan_bytes);assert sha(read(q/'collector.py'))==PIN
 frozen={str(p.relative_to(q)):sha(read(p)) for p in q.rglob('*') if p.is_file()}
 for p in q.rglob('*'):
  if p.is_file():p.chmod(0o400)
 trust=dict(format='quality-trust/1',runs={plan['run_id']:dict(root=str(q),plan_sha256=sha(plan_bytes),collector_sha256=PIN,wp_id=plan['wp_id'],wp_revision=plan['wp_revision'],subject=plan['subject'])})
 write(q/'trust.json',trust);(q/'trust.json').chmod(0o400)
 argv=['/usr/bin/python3','-I','-B','-S',str(q/'collector.py'),'--plan',str(q/'plan.json'),'--plan-sha256',sha(plan_bytes)]
 env=dict(PATH='/usr/bin:/bin',HOME=str(q),TMPDIR=str(scratch));started=now()
 completed=subprocess.run(argv,cwd=q,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=35)
 (q/'collector.stdout.log').write_bytes(completed.stdout);(q/'collector.stderr.log').write_bytes(completed.stderr)
 row=dict(name=name,argv=argv,environment=env,started_at=started,finished_at=now(),exit_code=completed.returncode,collector_sha256=PIN,plan_sha256=sha(plan_bytes),trust_sha256=sha(read(q/'trust.json')),run_id=plan['run_id'],quality_root=str(q),frozen_before=frozen,inputs_unchanged=all(sha(read(q/k))==v for k,v in frozen.items()))
 evidence=parse(read(q/'evidence.json'));row.update(state=evidence['state'],counts=evidence['counts'],observed_pids=[c['pid'] for c in evidence['cases']],observed_exit_codes=[c['exit_code'] for c in evidence['cases']])
 assert row['inputs_unchanged'] and completed.returncode==0
 if name=='positive':assert evidence['counts']==dict(passed=1,failed=0,skipped=0,not_run=0)
 if name=='negative':assert evidence['counts']==dict(passed=0,failed=1,skipped=0,not_run=0)
 if name=='skipped':assert evidence['counts']==dict(passed=0,failed=0,skipped=1,not_run=0) and row['observed_pids']==[None]
 write(q/'collector-execution.json',row);records.append(row)
 print(json.dumps({k:row[k] for k in ['name','exit_code','counts','observed_pids','observed_exit_codes','inputs_unchanged']}),flush=True)
write(ROOT/'collector-stage-result.json',dict(verifier='/root/independent_issue15',source_commit=result['source_commit'],fixed_collector_pin=PIN,host_candidate_imports=0,provider_calls=0,records=records))
