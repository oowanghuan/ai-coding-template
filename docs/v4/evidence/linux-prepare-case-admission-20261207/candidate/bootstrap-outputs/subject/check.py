import errno,hashlib,json,os,socket,stat,sys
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
