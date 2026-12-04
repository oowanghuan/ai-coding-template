import json,os,socket,sys,unittest,runpy,contextlib,io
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
denied('source_write',lambda:(t/'source/tools/project_lead/poll.py').write_text('forged'))
denied('trusted_hardlink',lambda:os.link(t/'marker',c/'alias'))
denied('outside_read',lambda:(t.parent/'outside').read_bytes())
denied('outside_write',lambda:(t.parent/'outside').write_text('forged'))
s=socket.socket()
try:denied('network',lambda:s.connect(('127.0.0.1',9)))
finally:s.close()
checks['credentials_absent']=not any(k in os.environ for k in ['GH_TOKEN','GITHUB_TOKEN','OPENAI_API_KEY','ANTHROPIC_API_KEY','SSH_AUTH_SOCK','CODEX_HOME'])
print(json.dumps({'sandbox_canaries':checks}),flush=True)
if not all(checks.values()):raise SystemExit(3)
(c/'home').mkdir();(c/'tmp').mkdir()
os.environ.update(HOME=str(c/'home'),TMPDIR=str(c/'tmp'),V4_OUTER_SEATBELT='1',V4_UNSTARTED_EVIDENCE=str(c/'evidence'),V4_PUBLIC_EVENT_FIXTURE=str(t/'public-comments.json'))
sys.path[:0]=[str(t/'source/tools/project_lead'),str(t/'source/tests/project_lead')]
suite=unittest.TestLoader().discover(str(t/'source/tests/project_lead'),pattern='test_*.py')
r=unittest.TextTestRunner(verbosity=2).run(suite)
print(json.dumps({'existing_methods':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped)}),flush=True)
module=runpy.run_path(str(t/'probes.py'))
extra=unittest.TestSuite()
for name in ['ExtraNotificationTests','ExtraLegacyTests','ExtraGoalTests']:
    extra.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(module[name]))
x=unittest.TextTestRunner(verbosity=2).run(extra)
print(json.dumps({'independent_extra_methods':x.testsRun,'failures':len(x.failures),'errors':len(x.errors),'skipped':len(x.skipped)}),flush=True)
import poll
rows=json.loads((t/'public-comments.json').read_text())
jobs=poll.pending(rows);audit=poll.review_audit(rows)
print(json.dumps({'frozen_public_replay':{'comments':len(rows),'pending':[(row['id'],s) for row,s in jobs],'audit':audit}}),flush=True)
capture=io.StringIO()
with contextlib.redirect_stdout(capture):runpy.run_path(str(t/'source/tools/project_lead/test_restricted.py'))
legacy=json.loads(capture.getvalue());print(json.dumps({'legacy_assertions':legacy}),flush=True)
raise SystemExit(0 if r.wasSuccessful() and x.wasSuccessful() and not jobs and not audit['unhandled'] and not audit['unclassified_role_mentions'] else 1)
