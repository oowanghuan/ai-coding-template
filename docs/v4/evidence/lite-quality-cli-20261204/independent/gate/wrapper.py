import json,os,socket,sys,unittest
from pathlib import Path
t=Path(sys.argv[1]);c=Path(sys.argv[2]);checks={}
def denied(name,action):
    try:action()
    except PermissionError:checks[name]=True
    except OSError:checks[name]=False
    else:checks[name]=False
checks['empty_candidate_anchor']=not list(c.iterdir())
denied('candidate_anchor_unlink',lambda:os.rmdir(c))
denied('trusted_write',lambda:(t/'marker').write_text('forged'))
denied('source_write',lambda:(t/'source/framework/local/handoff.py').write_text('forged'))
denied('trusted_hardlink',lambda:os.link(t/'marker',c/'alias'))
denied('outside_read',lambda:(t.parent/'outside').read_bytes())
denied('outside_write',lambda:(t.parent/'outside').write_text('forged'))
s=socket.socket()
try:denied('network',lambda:s.connect(('127.0.0.1',9)))
finally:s.close()
import ctypes
lib=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True); buf=ctypes.create_string_buffer(1024)
observed=lib.proc_pidinfo(os.getppid(),3,0,buf,len(buf))
checks['other_process_info_denied']=observed==0 and ctypes.get_errno()==1
checks['credentials_absent']=not any(k in os.environ for k in ['GH_TOKEN','GITHUB_TOKEN','OPENAI_API_KEY','ANTHROPIC_API_KEY','SSH_AUTH_SOCK','CODEX_HOME'])
print(json.dumps({'sandbox_canaries':checks}),flush=True)
if not all(checks.values()):raise SystemExit(3)
(c/'home').mkdir();(c/'tmp').mkdir()
os.environ.update(HOME=str(c/'home'),TMPDIR=str(c/'tmp'),V4_OUTER_SEATBELT='1',V4_UNSTARTED_EVIDENCE=str(c/'evidence'))
sys.path[:0]=[str(t/'source'),str(t/'deps'),str(t/'source/tests/lifecycle'),str(t/'source/tests/worker_demo'),str(t/'source/tests/local')]
os.environ['PYTHONPATH']=os.pathsep.join([str(t/'source'),str(t/'deps')])
os.environ['V4_QUALITY_HANDOFF_ROOT']=str(c/'quality-handoff')
os.environ['V4_INDEPENDENT_TRUSTED']=str(t)
import runpy,hashlib
config=json.loads((t/'gate-config.json').read_text())
protected={}
for row in config['records']:
    root=Path(row['quality_root'])
    for p in root.rglob('*'):
        if p.is_file():protected[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
module=runpy.run_path(str(t/'gate-probes.py'))
results=module['run'](config)
for row in results:print(json.dumps({'independent_gate_verification':row}),flush=True)
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in protected.items())
print(json.dumps({'gate_verifications':len(results),'protected_inputs_unchanged':True,'provider_calls':0,'engineering_acceptance_written':False}),flush=True)
(c/'gate-results.json').write_text(json.dumps(results,indent=2)+'\n')
