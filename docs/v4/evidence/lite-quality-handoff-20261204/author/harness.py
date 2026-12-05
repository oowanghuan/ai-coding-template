"""Reviewed-host candidate: fresh T/C, frozen sources, no host candidate imports."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import signal
import subprocess
import tempfile

REPO = Path('<REPOSITORY>')
DEPS = Path('<LOCAL_HOME>/.codex/v4-project-lead/wp302-evidence/preservation-receipt-20261203/run-j2jc1l7c/T/deps')
sha = lambda raw: hashlib.sha256(raw).hexdigest()
now = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


WRAPPER = r'''import json,os,socket,sys,unittest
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
'''


def profile(t, c):
    q = lambda p: json.dumps(str(p))
    reads = ['/System', '/usr', '/Library/Developer', '/Library/Apple', '/private/var/db/dyld',
             '/bin', '/sbin', '/private/preboot/Cryptexes', t, c]
    return '\n'.join(['(version 1)', '(deny default)', '(allow process*)',
        '(deny process-info* (target others))', '(allow file-read-metadata)',
        '(allow mach-lookup (global-name "com.apple.system.logger"))',
        '(deny mach-lookup (global-name "com.apple.securityd") (global-name "com.apple.security.agent"))',
        '(allow file-read* ' + ' '.join('(subpath ' + q(x) + ')' for x in reads) +
        ' (literal "/dev/null") (literal "/dev/urandom") (literal "/"))',
        '(allow file-map-executable)', '(allow file-write* (subpath ' + q(c) + ') (literal "/dev/null"))',
        '(deny file-write-unlink (literal ' + q(c) + '))', '(allow signal (target children))', ''])


def copied(source, target):
    if source.is_symlink() or not source.is_file():
        raise ValueError('input must be regular non-symlink: ' + str(source))
    data = source.read_bytes()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data); target.chmod(0o400)
    return sha(data)


def main():
    root = Path(tempfile.mkdtemp(prefix='run-', dir=str(Path.home()/'.codex/v4-project-lead/wp303-evidence/quality-handoff-20261204')))
    t = root / 'T'; c = root / 'C'; t.mkdir(mode=0o700); c.mkdir(mode=0o700)
    print('Evidence: ' + str(root), flush=True)
    before = {}; copies = {}; dependencies = {}
    names = {str(p.relative_to(REPO)) for directory in ('framework/core', 'framework/quality', 'framework/local', 'framework/lite', 'framework/recovery', 'framework/adapters')
             for p in (REPO / directory).glob('*.py')}
    names.update(str(p.relative_to(REPO)) for p in (REPO / 'schemas').glob('*.json'))
    names.update(str(p.relative_to(REPO)) for p in (REPO / 'tests/adapters').glob('*.py'))
    names.update(str(p.relative_to(REPO)) for directory in ('tests/quality', 'tests/lifecycle', 'tests/local', 'tests/recovery') for p in (REPO / directory).glob('*.py'))
    names.update(('scripts/v4_quality.py', 'scripts/run_worker_demo.py', 'scripts/v4_lite.py', 'tests/worker_demo/test_lite_intake.py', 'scripts/v4_lite_task.py', 'scripts/install_claude_tools.py', 'templates/project/planned.json', 'templates/project/BOOTSTRAP.md', 'scripts/v4_local.py', 'tests/lifecycle/test_lifecycle.py', 'examples/protocol/in-progress.json', 'tests/local/test_external.py', 'tests/local/test_launch_driver.py', 'adapters/PROTOCOL.md', 'adapters/codex/AGENTS.md', 'adapters/claude-code/CLAUDE.md'))
    for name in sorted(names):
        before[name] = copied(REPO / name, t / 'source' / name)
        copies['source/' + name] = before[name]
    for package in ('jsonschema', 'referencing', 'rpds', 'jsonschema_specifications', 'attrs', 'attr'):
        for source in sorted((DEPS / package).rglob('*')):
            if source.is_symlink(): raise ValueError('linked dependency')
            if source.is_file() and '__pycache__' not in source.parts:
                name = str(source.relative_to(DEPS))
                dependencies[name] = copied(source, t / 'deps' / name)
    dependencies['typing_extensions.py'] = copied(DEPS / 'typing_extensions.py', t / 'deps/typing_extensions.py')
    copies.update({'deps/' + name: value for name, value in dependencies.items()})
    git_env = dict(PATH='/usr/bin:/bin', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null')
    head = subprocess.run(['/usr/bin/git', '-C', str(REPO), 'rev-parse', 'HEAD'],
        env=git_env, check=True, capture_output=True).stdout.decode().strip()
    (t / 'harness.py.txt').write_bytes(Path(__file__).read_bytes())
    (t / 'wrapper.py').write_text(WRAPPER); (t / 'sandbox.sb').write_text(profile(t, c))
    (t / 'marker').write_text('protected synthetic marker\n')
    (root / 'outside').write_text('synthetic outside marker\n')
    controls = {name: sha((t / name).read_bytes()) for name in ('harness.py.txt', 'wrapper.py', 'sandbox.sb', 'marker')}
    argv = ['/usr/bin/sandbox-exec', '-f', str(t / 'sandbox.sb'), '/Library/Developer/CommandLineTools/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python', '-I', '-B', '-S',
            str(t / 'wrapper.py'), str(t), str(c)]
    env = dict(HOME=str(c / 'home'), TMPDIR=str(c / 'tmp'), PATH='/usr/bin:/bin:/usr/sbin:/sbin', LC_ALL='C', LANG='C')
    result = dict(argv=argv, environment=env, started_at=now(), source_commit=head, source_inputs=before,
        frozen_inputs=copies, controls=controls, evidence_level='synthetic_fixture', host_candidate_imports=0,
        provider_calls=0, scope='OD09 WP303 generic quality handoff; author-run isolated synthetic fixture only')
    write(t / 'launch.json', result); proc = None
    try:
        with (t / 'stdout.log').open('xb') as stdout, (t / 'stderr.log').open('xb') as stderr:
            proc = subprocess.Popen(argv, cwd=t, env=env, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, start_new_session=True)
            result['pid'] = proc.pid
            try: result.update(exit_code=proc.wait(timeout=600), outcome='observed_exit')
            except subprocess.TimeoutExpired:
                result.update(outcome='unknown', reason='test timeout; descendant stop not proven')
                os.killpg(proc.pid, signal.SIGTERM)
                try: proc.wait(timeout=5)
                except subprocess.TimeoutExpired: os.killpg(proc.pid, signal.SIGKILL); proc.wait(timeout=5)
                result['exit_code'] = proc.returncode
    except BaseException as error:
        result.update(outcome='error', error_type=type(error).__name__, error=str(error))
        if proc is not None and proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired: os.killpg(proc.pid, signal.SIGKILL); proc.wait(timeout=5)
            result['descendant_stop'] = 'unknown'
    finally:
        result['finished_at'] = now()
        result['source_after'] = {name: sha((REPO / name).read_bytes()) for name in before}
        result['source_unchanged'] = result['source_after'] == before
        result['frozen_unchanged'] = all(sha((t / name).read_bytes()) == value
                                       for name, value in {**copies, **controls}.items())
        result['logs'] = {name: sha((t / name).read_bytes()) for name in ('stdout.log', 'stderr.log') if (t / name).exists()}
        write(t / 'result.json', result)
    print(json.dumps({'result': str(t / 'result.json'), 'outcome': result['outcome'],
        'exit_code': result.get('exit_code'), 'frozen_unchanged': result['frozen_unchanged']}))
    return 0 if result.get('exit_code') == 0 and result['outcome'] == 'observed_exit' and result['frozen_unchanged'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
