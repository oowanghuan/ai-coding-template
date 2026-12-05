"""Finite author integration: stdlib host, A01 candidate/Gate, pinned collector."""
import ast
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import subprocess

BASE = Path(__file__).parent
RUN = BASE / 'run-y_colknh'
T = RUN / 'T'
PIN = 'f4ad7874c7dc9415f4dc0d1d26f2d4d095b42ef7580b786152f0886452d9ab6f'
PYTHON = '/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python'
EXPECTED = b'Welcome to a project with an explicit delivery boundary.\n'
ALTERED = b'An altered artifact that does not meet the independent oracle.\n'


def sha(data): return hashlib.sha256(data).hexdigest()
def canonical(value): return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()
def utc(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(path, value): path.write_bytes(canonical(value) + b'\n')


def read(path, limit=4 * 1024 * 1024):
    if path.resolve() != path or not path.is_absolute(): raise ValueError('noncanonical input')
    fd = os.open('/', 0x40000000 | os.O_DIRECTORY)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, 0x40000000 | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd); fd = child
        leaf = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            info = os.fstat(leaf)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit: raise ValueError('unsafe input')
            with os.fdopen(os.dup(leaf), 'rb') as stream: data = stream.read(limit + 1)
            if len(data) > limit: raise ValueError('input grew')
            return data
        finally: os.close(leaf)
    finally: os.close(fd)


def execute(argv, cwd, env, label, timeout=30):
    record = dict(argv=argv, cwd=str(cwd), environment=env, started_at=utc(), outcome='not_started')
    save(T / (label + '.launch.json'), record)
    with (T / (label + '.stdout.log')).open('xb') as stdout, (T / (label + '.stderr.log')).open('xb') as stderr:
        process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, start_new_session=True, close_fds=True)
        record.update(pid=process.pid, outcome='unknown'); save(T / (label + '.launch.json'), record)
        try: record.update(exit_code=process.wait(timeout=timeout), outcome='observed_exit')
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            try: process.wait(timeout=5)
            except subprocess.TimeoutExpired: os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=5)
            record.update(exit_code=process.returncode, reason='deadline; descendant stop unknown')
    record.update(finished_at=utc(), stdout_sha256=sha(read(T / (label + '.stdout.log'))),
                  stderr_sha256=sha(read(T / (label + '.stderr.log'))))
    save(T / (label + '.result.json'), record)
    return record


def policy(candidate):
    q = lambda p: json.dumps(str(p))
    roots = ['/System', '/usr', '/Library/Developer', '/Library/Apple', '/private/var/db/dyld',
             '/bin', '/sbin', '/private/preboot/Cryptexes', T, candidate]
    return '\n'.join(['(version 1)', '(deny default)', '(allow process*)',
        '(deny process-info* (target others))', '(allow file-read-metadata)', '(allow file-map-executable)',
        '(allow mach-lookup (global-name "com.apple.system.logger"))',
        '(deny mach-lookup (global-name "com.apple.securityd") (global-name "com.apple.security.agent"))',
        '(allow file-read* ' + ' '.join('(subpath ' + q(p) + ')' for p in roots) +
        ' (literal "/") (literal "/dev/null") (literal "/dev/urandom"))',
        '(allow file-write* (subpath ' + q(candidate) + ') (literal "/dev/null"))',
        '(deny file-write-unlink (literal ' + q(candidate) + '))', '(allow signal (target children))'])


WRAPPER = r'''import ctypes,json,os,socket,sys,unittest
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
'''


def main():
    initial = json.loads(read(T / 'result.json'))
    if not initial['frozen_unchanged'] or initial['exit_code'] != 0: raise ValueError('initial candidate run not complete')
    for name, value in {**initial['frozen_inputs'], **initial['controls']}.items():
        if sha(read(T / name, 64 * 1024 * 1024)) != value: raise ValueError('frozen input changed')
    collector = read(T / 'source/framework/quality/collector.py')
    if sha(collector) != PIN: raise ValueError('collector not independently reviewed exact bytes')
    # Parse a string constant as data; never import/execute repository code here.
    tree = ast.parse(read(T / 'source/scripts/run_worker_demo.py'))
    checker = next(ast.literal_eval(node.value).encode() for node in tree.body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'QUALITY_CHECKER' for target in node.targets))
    version = subprocess.run(['/usr/bin/python3', '-I', '-B', '-S', '--version'], capture_output=True,
        env=dict(PATH='/usr/bin:/bin', HOME=str(T), TMPDIR=str(T)), timeout=5, check=True).stdout.decode().strip().removeprefix('Python ')
    cases = {}; frozen = {}; projects = {}; deliveries = {}; project_hashes = {}
    for label, content in [('positive', EXPECTED), ('negative', ALTERED)]:
        original = RUN / 'C' / label; quality = T / ('quality-' + label); quality.mkdir(mode=0o700)
        source = quality / 'subject'; source.mkdir(mode=0o700)
        scratch = RUN / ('Q-' + label); scratch.mkdir(mode=0o700)
        capsule = json.loads(read(original / 'capsule.json'))
        capture = json.loads(read(original / 'capture.json'))
        binding = capture['binding']
        if (base64.b64decode(capture['content_base64'], validate=True) != content
                or binding['artifact_sha256'] != sha(content) or binding['provenance'] != 'synthetic_fixture'
                or sha(read(original / 'authority.raw.json')) != binding['authority_sha256']
                or capsule['entrypoint'] != 'check.py'
                or set(capsule['manifest']) != {'artifact.txt', 'check.py', 'delivery-binding.json'}):
            raise ValueError('actual exporter capture mismatch')
        data_files = {'artifact.txt':content, 'check.py':checker, 'delivery-binding.json':canonical(binding)}
        for name,data in data_files.items():
            if read(original / 'quality/subject' / name) != data: raise ValueError('capsule source changed')
            (source / name).write_bytes(data); (source / name).chmod(0o400)
        (quality / 'collector.py').write_bytes(collector); (quality / 'collector.py').chmod(0o400)
        oracle = dict(format='document-acceptance-oracle/1', wp_id=binding['wp_id'], wp_revision=binding['wp_revision'],
            criteria_ref='synthetic-independent-spec:welcome-document', tests=[dict(id='document-acceptance',
                required=True,input='',expected_exit=0,expected_stdout_sha256=sha(EXPECTED),timeout_seconds=5,skip_reason=None)])
        if json.loads(read(original / 'oracle.json')) != oracle: raise ValueError('oracle differs from host fixed specification')
        reviewed = dict(binding_sha256=sha(data_files['delivery-binding.json']),capsule_sha256=sha(canonical(capsule)),
            oracle_sha256=sha(canonical(oracle)),collector_sha256=PIN)
        args = dict(trusted_root=str(quality),scratch_root=str(scratch),run_id='document-'+label,
            capsule=capsule,oracle=oracle,reviewed=reviewed,python_version=version)
        cases[label]=args; save(quality/'controller-inputs.json',args)
        deliveries[label]=json.loads(read(original/'requests.json'))
        project_input=T/('project-'+label);project_input.mkdir(mode=0o700);project_hashes[label]={}
        for file in sorted((original/'project-snapshot').rglob('*')):
            if file.is_symlink():raise ValueError('linked fixture transport input')
            if file.is_file():
                data=read(file,16*1024*1024);relative=file.relative_to(original/'project-snapshot')
                target=project_input/relative;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                target.write_bytes(data);target.chmod(0o400);project_hashes[label][str(relative)]=sha(data)
        if project_hashes[label]['.ai-org/state.json']!=binding['authority_sha256']:raise ValueError('original Store transport changed')
        projects[label]=str(project_input)
        save(quality/'original-delivery-requests.json',deliveries[label])
        frozen[label]={name:sha(read(source/name)) for name in data_files}
    config=dict(cases=cases,trust_pins={},projects=projects,deliveries=deliveries);save(T/'integration-config.json',config)
    (T/'integration-wrapper.py').write_text(WRAPPER)
    (T/'integration.py.txt').write_bytes(Path(__file__).read_bytes())
    summary=dict(scope='author actual CLI export-to-Gate integration using preserved synthetic Store snapshots; not independent acceptance',
        source_commit=initial['source_commit'],started_at=utc(),provider_calls=0,host_candidate_imports=0,
        engineering_accepted=False,collector_sha256=PIN,stages={},frozen_subjects=frozen,transported_synthetic_projects=project_hashes)
    for stage in ('prepare','gate'):
        save(T/(stage+'-config.json'),config)
        c=RUN/('C-'+stage);c.mkdir(mode=0o700)
        policy_path=T/(stage+'.sb');policy_path.write_text(policy(c))
        env=dict(HOME=str(c/'home'),TMPDIR=str(c/'tmp'),PATH='/usr/bin:/bin:/usr/sbin:/sbin',LC_ALL='C',LANG='C')
        run=execute(['/usr/bin/sandbox-exec','-f',str(policy_path),PYTHON,'-I','-B','-S',
            str(T/'integration-wrapper.py'),str(T),str(c),stage],T,env,stage)
        run['control_hashes']={name:sha(read(T/name)) for name in ['integration-wrapper.py','integration.py.txt',stage+'.sb',stage+'-config.json']}
        summary['stages'][stage]=run;save(T/'integration-result.json',summary)
        if run['outcome']!='observed_exit' or run['exit_code']!=0:raise ValueError(stage+' failed')
        if stage=='gate':break
        for label,args in cases.items():
            quality=Path(args['trusted_root']);capsule=args['capsule'];oracle=args['oracle']
            plan=json.loads(read(c/(label+'.plan.json')))
            expected=dict(format='quality-plan/1',run_id=args['run_id'],wp_id=oracle['wp_id'],wp_revision=oracle['wp_revision'],kind='document',
                trusted_root=str(quality),scratch_root=args['scratch_root'],subject_root=str(quality/'subject'),entrypoint='check.py',
                subject=capsule['subject'],commit_object=capsule['commit_object'],manifest=capsule['manifest'],collector_sha256=PIN,
                environment=dict(platform='darwin',python='/usr/bin/python3',python_version=version,sandbox='macos-seatbelt'),tests=oracle['tests'])
            if plan!=expected:raise ValueError('candidate plan differs from fixed controller inputs')
            raw=canonical(plan);(quality/'plan.json').write_bytes(raw)
            trust=dict(format='quality-trust/1',runs={args['run_id']:dict(root=str(quality),plan_sha256=sha(raw),
                collector_sha256=PIN,wp_id=plan['wp_id'],wp_revision=plan['wp_revision'],subject=plan['subject'])})
            trust_raw=canonical(trust);(quality/'trust.json').write_bytes(trust_raw);config['trust_pins'][label]=sha(trust_raw)
            env=dict(HOME=str(quality),TMPDIR=args['scratch_root'],PATH='/usr/bin:/bin',LC_ALL='C',LANG='C')
            collected=execute(['/usr/bin/python3','-I','-B','-S',str(quality/'collector.py'),'--plan',str(quality/'plan.json'),
                '--plan-sha256',sha(raw)],quality,env,'collector-'+label)
            summary['stages']['collector-'+label]=collected;save(T/'integration-result.json',summary)
            if collected['outcome']!='observed_exit' or collected['exit_code']!=0:raise ValueError('collector outcome unknown')
        save(T/'integration-config.json',config)
    for label,files in project_hashes.items():
        if any(sha(read(T/('project-'+label)/name,16*1024*1024))!=value for name,value in files.items()):raise ValueError('frozen fixture project changed')
    for label,files in frozen.items():
        if any(sha(read(T/('quality-'+label)/'subject'/name))!=value for name,value in files.items()):raise ValueError('subject changed')
    if any(sha(read(T/name,64*1024*1024))!=value for name,value in {**initial['frozen_inputs'],**initial['controls']}.items()):raise ValueError('frozen source changed')
    summary.update(finished_at=utc(),frozen_unchanged=True,gates=json.loads(read(RUN/'C-gate/gates.json')),outcome='observed_complete')
    save(T/'integration-result.json',summary)
    print(json.dumps({'result':str(T/'integration-result.json'),'gates':{k:v['status'] for k,v in summary['gates'].items()}}))


if __name__=='__main__':main()
