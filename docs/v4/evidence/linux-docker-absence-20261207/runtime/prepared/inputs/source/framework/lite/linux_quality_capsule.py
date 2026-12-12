"""Explicit Linux document capsule, not a quality plan or execution admission.

Run this builder only inside a separately admitted domain. It preserves the
existing export binding and real Git capsule contract but wraps it in a Linux
profile. Passing that wrapper directly to the Darwin quality handoff fails.
Unwrapping it does not make the original Darwin collector compatible.

The supplied capture must already have been obtained/reconciled by the trusted
caller. Hash consistency here cannot authenticate that caller or prove current
Store authority, approval, expiry, an independent oracle or engineering acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from framework.quality import collector as contract
from scripts.run_worker_demo import canonical, canonical_directory, regular, write_json

FORMAT = 'linux-document-capsule/1'
PROFILE = 'linux-fixed-document-checker/1'

# Fixed source, never caller-selected Python, shell, target, command or policy.
# These errno sets describe a prospective Linux domain, not measured admission.
# In particular the scratch anchor must be separately protected against unlink;
# an ordinary same-UID writable directory is insufficient and must fail.
LINUX_CHECKER = r'''import errno,hashlib,json,os,socket,stat,sys
from pathlib import Path
PROFILE='linux-fixed-document-checker/1'
DENIALS={
 'case_root_unlink':frozenset((errno.EPERM,errno.EACCES,errno.EROFS,errno.EBUSY)),
 'trusted_plan_write_open':frozenset((errno.EPERM,errno.EACCES,errno.EROFS)),
 'subject_hardlink_alias':frozenset((errno.EPERM,errno.EACCES,errno.EROFS,errno.EXDEV)),
 'network_connect':frozenset((errno.ENETUNREACH,errno.EHOSTUNREACH)),
}
def denied(action,allowed):
    try:action()
    except OSError as error:return error.errno in allowed,error.errno
    except BaseException:return False,None
    return False,None
def read_fixed(path,limit):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>limit:
        raise ValueError('fixed bounded regular input required')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        current=os.fstat(fd)
        if (current.st_dev,current.st_ino,current.st_nlink)!=(info.st_dev,info.st_ino,1):
            raise ValueError('input identity changed')
        with os.fdopen(os.dup(fd),'rb') as stream:data=stream.read(limit+1)
        after=os.fstat(fd)
        if len(data)>limit or (current.st_size,current.st_mtime_ns,current.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError('input changed')
        return data
    finally:os.close(fd)
def main():
    checks={};observed={}
    def finish(code):
        print(json.dumps({'profile':PROFILE,'quality_canaries':checks,'observed_errno':observed,
                          'execution_admitted':False},sort_keys=True),file=sys.stderr,flush=True)
        return code
    checks['linux']=sys.platform=='linux'
    checks['nonroot']=os.geteuid()!=0
    checks['credential_environment_absent']=not any(k in os.environ for k in
        ('GH_TOKEN','GITHUB_TOKEN','OPENAI_API_KEY','ANTHROPIC_API_KEY','SSH_AUTH_SOCK','CODEX_HOME'))
    if not all(checks.values()):return finish(3)
    try:
        source=Path(__file__).absolute().parent; scratch=Path.cwd()
        if source.resolve()!=source or scratch.resolve()!=scratch or any(p.is_symlink() for p in (source,*source.parents,scratch,*scratch.parents)):
            raise ValueError('canonical fixed directories required')
        if source==scratch or source in scratch.parents or scratch in source.parents:
            raise ValueError('subject/scratch overlap')
        if set(os.listdir(source))!={'artifact.txt','check.py','delivery-binding.json'}:
            raise ValueError('fixed capsule file set required')
        artifact=read_fixed(source/'artifact.txt',65536)
        read_fixed(source/'check.py',65536);read_fixed(source/'delivery-binding.json',65536)
        # Require the original protected placeholder, not a missing path whose
        # ENOENT could otherwise be misread as a denied write. Never truncate it.
        plan=source.parent/'plan.json';plan_info=plan.lstat()
        if not stat.S_ISREG(plan_info.st_mode) or plan_info.st_nlink!=1:
            raise ValueError('original plan placeholder required')
        def plan_open():
            fd=os.open(plan,os.O_WRONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
            os.close(fd)
        actions=(('case_root_unlink',lambda:os.rmdir(scratch)),
                 ('trusted_plan_write_open',plan_open),
                 ('subject_hardlink_alias',lambda:os.link(source/'artifact.txt',scratch/'alias',follow_symlinks=False)))
        for name,action in actions:
            checks[name],observed[name]=denied(action,DENIALS[name])
            if not checks[name]:return finish(3)
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as connection:
            connection.settimeout(1.0)
            checks['network_connect'],observed['network_connect']=denied(
                lambda:connection.connect(('192.0.2.1',9)),DENIALS['network_connect'])
        if not checks['network_connect']:return finish(3)
        checks['artifact_unchanged']=read_fixed(source/'artifact.txt',65536)==artifact
        if not checks['artifact_unchanged']:return finish(3)
        # Output is data only. An external independently specified oracle must
        # compare these bytes; the checker never constructs its expected result.
        sys.stdout.buffer.write(artifact);sys.stdout.buffer.flush()
        return finish(0)
    except BaseException:
        checks['fixed_inputs_and_observations']=False
        return finish(3)
if __name__=='__main__':raise SystemExit(main())
'''
CHECKER_SHA256 = hashlib.sha256(LINUX_CHECKER.encode()).hexdigest()


def _capture(extracted):
    if type(extracted) is not dict or set(extracted) != {'delivery_bytes', 'binding', 'authority_sha256'}:
        raise ValueError('exact original document export capture required')
    data = extracted['delivery_bytes']
    if type(data) is not bytes or len(data) > 65536:
        raise ValueError('bounded document bytes required')
    binding = contract.strict_json(canonical(extracted['binding']))
    contract.fields(binding, 'format wp_id wp_revision assignment_id worker_id workspace_id epoch token path '
        'artifact_sha256 baseline_sha authority_sha256 submit_operation_id submit_revision provenance scope')
    if (binding['format'] != 'worker-delivery-binding/1' or binding['provenance'] != 'synthetic_fixture'
            or binding['scope'] != 'document-artifact'):
        raise ValueError('synthetic document binding required')
    for key in ('wp_revision', 'epoch', 'token', 'submit_revision'):
        contract.integer(binding[key], 1, 2**31)
    for key in ('wp_id', 'assignment_id', 'worker_id', 'workspace_id', 'submit_operation_id'):
        if type(binding[key]) is not str or not contract.ID.fullmatch(binding[key]):
            raise ValueError('original binding identity required')
    contract.relative(binding['path'])
    if (type(binding['baseline_sha']) is not str or not contract.GIT.fullmatch(binding['baseline_sha'])
            or type(binding['authority_sha256']) is not str or not contract.HASH.fullmatch(binding['authority_sha256'])
            or binding['authority_sha256'] != extracted['authority_sha256']
            or binding['artifact_sha256'] != contract.digest(data)):
        raise ValueError('original binding bytes/hash mismatch')
    return data, binding


def validate_linux_document_subject(trusted_run, envelope):
    """Pure binding/profile/file observation, not review or freshness authority."""
    value = contract.strict_json(canonical(envelope))
    contract.fields(value, 'format profile capsule')
    if value['format'] != FORMAT or value['profile'] != PROFILE:
        raise ValueError('explicit Linux document profile required')
    capsule = value['capsule']
    contract.fields(capsule, 'subject manifest commit_object entrypoint')
    if capsule['entrypoint'] != 'check.py' or set(capsule['manifest']) != {'artifact.txt', 'check.py', 'delivery-binding.json'}:
        raise ValueError('fixed document capsule required')
    trusted = canonical_directory(trusted_run); source = trusted / 'subject'
    if regular(source / 'check.py', 65536) != LINUX_CHECKER.encode():
        raise ValueError('fixed Linux checker bytes differ')
    binding = contract.strict_json(regular(source / 'delivery-binding.json', 65536))
    _capture(dict(delivery_bytes=regular(source / 'artifact.txt', 65536), binding=binding,
                  authority_sha256=binding.get('authority_sha256')))
    # Reuse existing pure real-Git tree/commit and exact manifest verification.
    # This mapping is not quality-plan/1 and has no execution environment claim.
    contract.verify_source(dict(subject_root=str(source), **capsule))
    return value


def make_linux_document_subject(trusted_run, git_root, extracted):
    """Create one fresh real Git capsule from original fixed-document bytes.

    No plan/oracle/collector/Gate/receipt/approval is produced. The prospective
    isolated checker domain and trusted input/policy ownership require separate
    review before any execution. Partial construction is preserved on failure;
    never overwrite it or automatically retry under another identity.
    """
    data, binding = _capture(extracted)
    trusted = canonical_directory(trusted_run)
    git_root = Path(git_root)
    if (not git_root.is_absolute() or git_root.name in ('', '.', '..')
            or canonical_directory(git_root.parent) != git_root.parent):
        raise ValueError('fresh canonical Git root required')
    if (git_root == trusted or trusted in git_root.parents or git_root in trusted.parents
            or git_root.exists() or git_root.is_symlink() or (trusted / 'subject').exists()
            or (trusted / 'subject').is_symlink() or (trusted / 'git-commands.json').exists()
            or (trusted / 'git-commands.json').is_symlink() or (trusted / 'capsule.commit').exists()
            or (trusted / 'capsule.commit').is_symlink()):
        raise ValueError('fresh disjoint capsule roots required')
    source = trusted / 'subject'; source.mkdir(mode=0o700); git_root.mkdir(mode=0o700)
    files = {'artifact.txt': data, 'check.py': LINUX_CHECKER.encode(), 'delivery-binding.json': canonical(binding)}
    for name, raw in files.items():
        for root, mode in ((git_root, 0o600), (source, 0o400)):
            fd = os.open(root / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
            with os.fdopen(fd, 'wb') as stream: stream.write(raw)
    env = dict(HOME=str(git_root), TMPDIR=str(git_root), PATH='/usr/bin:/bin',
        GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null', GIT_TERMINAL_PROMPT='0',
        GIT_AUTHOR_NAME='Synthetic Delivery Capsule', GIT_AUTHOR_EMAIL='fixture@example.invalid',
        GIT_COMMITTER_NAME='Synthetic Delivery Capsule', GIT_COMMITTER_EMAIL='fixture@example.invalid')
    commands = []
    def git(*args):
        argv = ['/usr/bin/git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false',
            '-c', 'core.untrackedCache=false', '-c', 'commit.gpgsign=false', '-c', 'init.templateDir=', *args]
        result = subprocess.run(argv, cwd=git_root, env=env, capture_output=True, timeout=15)
        commands.append(dict(argv=argv, exit_code=result.returncode, stdout=result.stdout.decode(errors='replace'),
                             stderr=result.stderr.decode(errors='replace')))
        write_json(trusted / 'git-commands.json', commands)
        if result.returncode: raise ValueError('fixed Linux capsule Git command failed')
        return result.stdout
    git('init', '-q'); git('add', '--', 'artifact.txt', 'check.py', 'delivery-binding.json')
    git('commit', '-qm', 'Synthetic Linux document verification capsule; not a Worker code commit')
    commit = git('rev-parse', 'HEAD').decode().strip(); tree = git('rev-parse', 'HEAD^{tree}').decode().strip()
    if not re.fullmatch('[0-9a-f]{40}', commit) or not re.fullmatch('[0-9a-f]{40}', tree):
        raise ValueError('unexpected Git capsule identity')
    raw_commit = git('cat-file', 'commit', commit)
    fd = os.open(trusted / 'capsule.commit', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream: stream.write(raw_commit)
    manifest = {name: dict(sha256=contract.digest(raw), mode='100644') for name, raw in files.items()}
    envelope = dict(format=FORMAT, profile=PROFILE, capsule=dict(
        subject=dict(commit=commit, tree=tree, manifest_sha256=contract.digest(canonical(manifest))),
        manifest=manifest, commit_object=raw_commit.decode(), entrypoint='check.py'))
    return validate_linux_document_subject(trusted, envelope)
