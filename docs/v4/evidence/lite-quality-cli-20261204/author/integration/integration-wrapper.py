import ctypes,json,os,socket,sys,unittest
from pathlib import Path
t=Path(sys.argv[1]);c=Path(sys.argv[2]);mode=sys.argv[3];checks={}
def denied(name,action):
    try:action()
    except PermissionError:checks[name]=True
    else:checks[name]=False
checks['empty_anchor']=not list(c.iterdir())
denied('anchor_unlink',lambda:os.rmdir(c))
denied('trusted_write',lambda:(t/'marker').write_text('forged'))
denied('source_write',lambda:(t/'source/framework/lite/quality_handoff.py').write_text('forged'))
denied('trusted_hardlink',lambda:os.link(t/'marker',c/'alias'))
denied('outside_read',lambda:(t.parent/'outside').read_bytes())
denied('outside_write',lambda:(t.parent/'outside').write_text('forged'))
s=socket.socket()
try:denied('network',lambda:s.connect(('127.0.0.1',9)))
finally:s.close()
lib=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True);buf=ctypes.create_string_buffer(1024)
observed=lib.proc_pidinfo(os.getppid(),3,0,buf,len(buf))
checks['other_process_info_denied']=observed==0 and ctypes.get_errno()==1
checks['credentials_absent']=not any(k in os.environ for k in ['GH_TOKEN','GITHUB_TOKEN','OPENAI_API_KEY','ANTHROPIC_API_KEY','SSH_AUTH_SOCK','CODEX_HOME'])
print(json.dumps({'sandbox_canaries':checks}),flush=True)
if not all(checks.values()):raise SystemExit(3)
(c/'home').mkdir();(c/'tmp').mkdir();os.environ.update(HOME=str(c/'home'),TMPDIR=str(c/'tmp'),V4_OUTER_SEATBELT='1')
sys.path[:0]=[str(t/'source'),str(t/'deps'),str(t/'source/tests/quality')]
config=json.loads((t/(mode+'-config.json')).read_bytes())
if mode=='prepare':
    import hashlib,shutil,subprocess
    os.environ['PYTHONPATH']=os.pathsep.join([str(t/'source'),str(t/'deps')])
    for label,args in config['cases'].items():
        project=c/(label+'-project');shutil.copytree(config['projects'][label],project)
        # Only the existing cooperative Store lock needs write access for reads.
        (project/'.ai-org/lock').chmod(0o600)
        before=(project/'.ai-org/state.json').read_bytes()
        request=dict(format='lite-quality-request/1',delivery=config['deliveries'][label],quality=args)
        request_path=c/(label+'.request.json');request_path.write_text(json.dumps(request,indent=2)+'\n')
        request_bytes=request_path.read_bytes()
        argv=[sys.executable,'-B','-S',str(t/'source/scripts/v4_lite.py'),'prepare-quality','--root',str(project),'--input',str(request_path)]
        import datetime
        started=datetime.datetime.now(datetime.timezone.utc).isoformat()
        result=subprocess.run(argv,capture_output=True,text=True,timeout=20)
        interaction=dict(argv=argv,started_at=started,finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr,input_sha256=hashlib.sha256(request_bytes).hexdigest(),
            request_unchanged=request_path.read_bytes()==request_bytes,authority_sha256=hashlib.sha256(before).hexdigest(),
            authority_unchanged=(project/'.ai-org/state.json').read_bytes()==before,engineering_accepted=False)
        (c/(label+'.cli.json')).write_text(json.dumps(interaction,indent=2)+'\n')
        if result.returncode or not interaction['request_unchanged'] or not interaction['authority_unchanged']:raise ValueError('actual CLI preparation failed')
        plan=json.loads(result.stdout)
        (c/(label+'.plan.json')).write_text(json.dumps(plan))
    print(json.dumps({'prepared_via_actual_cli':list(config['cases']),'authority_written':False,'engineering_accepted':False}),flush=True)
else:
    from framework.quality.gate import verify_bundle
    results={}
    for label in config['cases']:
        quality=t/('quality-'+label)
        import hashlib
        pin=hashlib.sha256((quality/'trust.json').read_bytes()).hexdigest()
        # Pin was supplied outside candidate execution in protected config.
        if pin!=config['trust_pins'][label]:raise ValueError('controller trust pin mismatch')
        results[label]=verify_bundle(quality/'trust.json',config['trust_pins'][label],config['cases'][label]['run_id'])
    (c/'gates.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results),flush=True)
    if results['positive']['status']!='passed' or results['negative']['status']!='failed':raise SystemExit(4)
    # Separate existing Gate unit fixtures test unknown/required-skip refusal;
    # no actual collector receipt is rewritten to manufacture a negative.
    import test_gate
    suite=unittest.TestSuite()
    cls=next(value for value in vars(test_gate).values() if isinstance(value,type) and issubclass(value,unittest.TestCase) and hasattr(value,'test_collection_error_and_unknown_are_unverifiable'))
    for name in ['test_required_skip_is_failed','test_collection_error_and_unknown_are_unverifiable']:
        suite.addTest(cls(name))
    r=unittest.TextTestRunner(verbosity=2).run(suite)
    if not r.wasSuccessful():raise SystemExit(5)
