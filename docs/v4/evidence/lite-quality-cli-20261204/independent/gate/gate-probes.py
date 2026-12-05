"""A01-only Gate verification; real bundles plus explicitly injected corruption."""
import hashlib,json
from pathlib import Path
from unittest.mock import patch
from framework.quality import gate


def run(config):
 results=[]
 for row in config['records']:
  path=Path(row['quality_root'])/'trust.json'
  observed=gate.verify_bundle(path,row['trust_sha256'],row['run_id'])
  expected='passed' if row['name']=='positive' else 'failed'
  assert observed['status']==expected,(row['name'],observed)
  results.append(dict(name=row['name'],input_kind='actual_collector_bundle',expected=expected,result=observed))
 positive=config['records'][0];negative=config['records'][1]
 def verify(row,pin=None,identity=None):return gate.verify_bundle(Path(row['quality_root'])/'trust.json',pin or row['trust_sha256'],identity or row['run_id'])
 for name,observed in [('wrong-operator-pin',verify(positive,pin='0'*64)),('stale-run-identity',verify(positive,identity='not-registered'))]:
  assert observed['status']=='unverifiable';results.append(dict(name=name,input_kind='explicit_wrong_controller_input',expected='unverifiable',result=observed))
 actual_read=gate.read_bytes
 def injected(name,row,filename,mutate,pin=None):
  target=Path(row['quality_root'])/filename
  original=actual_read(target);value=gate.parse(original);mutate(value);changed=gate.canonical(value)
  def read(path,*args,**kwargs):return changed if Path(path)==target else actual_read(path,*args,**kwargs)
  with patch.object(gate,'read_bytes',side_effect=read):observed=verify(row,pin=gate.digest(changed) if pin=='updated-trust' else None)
  assert observed['status']=='unverifiable',(name,observed)
  assert actual_read(target)==original
  results.append(dict(name=name,input_kind='in_memory_corruption_only_not_real_execution_outcome',expected='unverifiable',original_sha256=gate.digest(original),injected_sha256=gate.digest(changed),result=observed))
 injected('unknown-receipt',positive,'evidence.json',lambda v:v.update(state='unknown'))
 injected('changed-oracle-plan',positive,'plan.json',lambda v:v['tests'][0].update(expected_stdout_sha256='0'*64))
 injected('stale-reviewed-revision',positive,'trust.json',lambda v:v['runs'][positive['run_id']].update(wp_revision=v['runs'][positive['run_id']]['wp_revision']+1),pin='updated-trust')
 def pretend(v):
  v['cases'][0]['status']='passed';v['counts'].update(passed=1,failed=0)
 injected('claimed-pass-on-real-failed-output',negative,'evidence.json',pretend)
 return results
