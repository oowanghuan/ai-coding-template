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
sys.path[:0]=[str(t/'source'),str(t/'deps'),str(t/'source/tests/local'),str(t/'source/tests/lifecycle'),str(t/'source/tests/worker_demo')]
os.environ['PYTHONPATH']=os.pathsep.join([str(t/'source'),str(t/'deps')])
os.environ['V4_LITE_DELIVERY_EVIDENCE']=str(c/'evidence')
suite=unittest.TestSuite()
for directory,pattern in [('quality', 'test_lite_cli.py')]:
    suite.addTests(unittest.TestLoader().discover(str(t/'source/tests'/directory),pattern=pattern))
class Recorder(unittest.TextTestResult):
    def stopTest(self,test):
        if hasattr(test,'interactions'):
            evidence=c/'test-interactions';evidence.mkdir(exist_ok=True)
            (evidence/(test._testMethodName+'.json')).write_text(json.dumps(test.interactions,indent=2)+'\n')
        super().stopTest(test)
r=unittest.TextTestRunner(verbosity=2,resultclass=Recorder).run(suite)
print(json.dumps({'run':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped)}),flush=True)
if r.wasSuccessful():
    import base64,shutil
    import test_lite_delivery as journey
    import test_lite_cli as cli_fixture
    expected=b'Welcome to a project with an explicit delivery boundary.\n'
    for label,data in [('positive',expected),('negative',b'An altered artifact that does not meet the independent oracle.\n')]:
        journey.CONTENT=data
        case=cli_fixture.LiteQualityCLITests('test_actual_export_then_prepare_cli_preserves_original_receipts_and_authority')
        case.setUp()
        root=c/label;root.mkdir()
        shutil.copytree(Path(case.quality['trusted_root']),root/'quality')
        # Explicit transport snapshot of a synthetic product fixture, not a new
        # runtime authority or migration of the credentialed Project Lead state.
        shutil.copytree(case.root,root/'project-snapshot')
        for name,value in [('capsule.json',case.quality['capsule']),('oracle.json',case.quality['oracle']),('requests.json',case.export_request),
                           ('authority.json',case.state()),('capture.json',case.exported),('child.json',case.child_evidence),
                           ('cli-export.json',case.interactions)]:
            (root/name).write_text(json.dumps(value,indent=2)+'\n')
        (root/'authority.raw.json').write_bytes(case.state_path.read_bytes())
        case.doCleanups()
raise SystemExit(0 if r.wasSuccessful() else 1)
