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
sys.path[:0]=[str(t/'source'),str(t/'deps'),str(t/'source/tests/lifecycle'),str(t/'source/tests/worker_demo')]
os.environ['PYTHONPATH']=os.pathsep.join([str(t/'source'),str(t/'deps')])
os.environ['V4_LITE_DELIVERY_EVIDENCE']=str(c/'evidence')
suite=unittest.TestSuite()
for directory,pattern in [('quality', 'test_lite_handoff.py')]:
    suite.addTests(unittest.TestLoader().discover(str(t/'source/tests'/directory),pattern=pattern))
r=unittest.TextTestRunner(verbosity=2).run(suite)
print(json.dumps({'run':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped)}),flush=True)
if r.wasSuccessful():
    import base64
    sys.path.insert(0,str(t/'source/tests/local'))
    import test_lite_delivery as journey
    from framework.quality import collector as contract
    from scripts.run_worker_demo import make_quality_subject
    expected=b'Welcome to a project with an explicit delivery boundary.\n'
    for label,data in [('positive',expected),('negative',b'An altered artifact that does not meet the independent oracle.\n')]:
        journey.CONTENT=data
        case=journey.DeliveryTests('test_complete_journey_and_cli_export_without_acceptance_or_authority_write')
        case.setUp()
        extracted=case.export()
        root=c/label;root.mkdir();quality=root/'quality';quality.mkdir();scratch=root/'scratch';scratch.mkdir()
        capsule=make_quality_subject(quality,root/'git-capsule',extracted)
        oracle=dict(format='document-acceptance-oracle/1',wp_id=extracted['binding']['wp_id'],wp_revision=extracted['binding']['wp_revision'],
            criteria_ref='synthetic-independent-document-bytes:welcome-boundary',tests=[dict(id='document-acceptance',required=True,input='',expected_exit=0,
            expected_stdout_sha256=contract.digest(expected),timeout_seconds=5,skip_reason=None)])
        for name,value in [('capsule.json',capsule),('oracle.json',oracle),('requests.json',case.export_request),('authority.json',case.state()),
                           ('capture.json',dict(binding=extracted['binding'],authority_sha256=extracted['authority_sha256'],content_base64=base64.b64encode(extracted['delivery_bytes']).decode())),
                           ('child.json',case.child_evidence)]:
            (root/name).write_text(json.dumps(value,indent=2)+'\n')
        (root/'authority.raw.json').write_bytes(case.state_path.read_bytes())
        case.doCleanups()
raise SystemExit(0 if r.wasSuccessful() else 1)
