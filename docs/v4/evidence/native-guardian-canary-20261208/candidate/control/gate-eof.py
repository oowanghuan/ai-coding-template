"""Fixed negative gate harness. SOURCE ONLY. No arguments except original pin.

Outer capture sends zero bytes then closes its own gate; immutable inner launcher
still requires its exact original frame. The one fixed save interception only
waits for independent live FD observations within the SAME ten-second deadline.
It is not product admission and never evaluates subject source on the host.
"""
import hashlib,json,os,re,signal,sys,time,types
from pathlib import Path
BASE=Path('/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-manager-20261208')
ROOT=Path('/home/ubuntu/.local/state/v4-setup/protected-checker-guardian-gate-eof-20261208')
LAUNCHER=ROOT/'control/checker-launcher.py'
SINGLE_SHA='2a950ff179cd77afc31443b4416af92cd00b3da9144d83803d35591a7ca2941f'
CHECKER_SHA='ddcdc61981200a743cc10f7648bf0c5389fe61a8d3e139aadd4499281c976c25'
LAUNCHER_SHA='16ba584ce1e44d6ed28ee6a95c666b98d0f9ad2ae63191f7ac834132f78c363b'
CASE='ordinary_and_negative'


def require(value):
    if not value:raise ValueError('fixed gate EOF canary unresolved')


def exact_file(path,pin):
    import stat
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        info=os.fstat(fd);require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size<=1048576)
        raw=os.read(fd,1048577);after=os.fstat(fd)
        require(len(raw)==info.st_size and (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)==
            (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
            and hashlib.sha256(raw).hexdigest()==pin)
        return raw
    finally:os.close(fd)


def main():
    require(sys.platform=='linux' and os.getuid()==os.geteuid()==1000 and len(sys.argv)==2
        and sys.argv[0]==str(BASE/'control/gate-eof.py') and re.fullmatch('[0-9a-f]{64}',sys.argv[1]))
    pin=sys.argv[1]
    launch=types.ModuleType('fixed_gate_eof_launcher')
    exec(compile(exact_file(LAUNCHER,LAUNCHER_SHA),str(LAUNCHER),'exec'),launch.__dict__)
    config,inputs,frozen=launch.load(pin)
    require(config['format']=='protected-expense-launch/3' and config['single_sha256']==SINGLE_SHA
        and config['checker_sha256']==CHECKER_SHA)
    checker=types.ModuleType('fixed_gate_checker');single=types.ModuleType('fixed_gate_single')
    exec(compile(exact_file(launch.CHECKER,CHECKER_SHA),str(launch.CHECKER),'exec'),checker.__dict__)
    exec(compile(exact_file(launch.SINGLE,SINGLE_SHA),str(launch.SINGLE),'exec'),single.__dict__)
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):signal.signal(sig,launch.stop_requested)
    case=launch.parsed(launch.read(inputs/'acceptance-cases.json'))['cases'][0];require(case['id']==CASE)
    output=launch.OUTPUT/'expense-check';output.mkdir(mode=0o700)
    root=output/CASE;root.mkdir(mode=0o700);(root/'work').mkdir(mode=0o700)
    launch.save(root/'input.csv',case['csv'].encode())
    launch.save(root/'gate-harness-intent.json',launch.canonical(dict(format='guardian-gate-eof-intent/1',
        registration_sha256=pin,case_id=CASE,operation_id=config['operation_id']+':'+CASE,
        frame_sha256=launch.sha(b''),inner_frame_sha256=launch.sha(launch.RELEASE),state='attempted')))
    original_save=launch.save
    def save_and_observe(path,raw):
        original_save(path,raw)
        if path!=root/'release-intent.json':return
        intent=launch.parsed(launch.read(root/'guardian-intent.json'))
        original_save(root/'gate-observation-ready.json',launch.canonical(dict(registration_sha256=pin,deadline_monotonic_ns=intent['deadline_monotonic_ns'])))
        handshake=BASE/'runs/gate-eof/manager-observed.json'
        while not handshake.exists():
            require(not launch.STOP and time.monotonic_ns()<intent['deadline_monotonic_ns']
                and time.time()<launch.timestamp(config['expires_at']))
            time.sleep(.005)
        expected=launch.parsed(launch.read(root/'guardian-observed.json'))
        observed=launch.parsed(launch.read(handshake))
        require(set(observed)=={'format','registration_sha256','guardian','child','observation_sha256'}
            and observed['format']=='guardian-gate-observed/1' and observed['registration_sha256']==pin
            and launch.canonical(observed['guardian'])==launch.canonical(expected['guardian'])
            and launch.canonical(observed['child'])==launch.canonical(expected['child'])
            and observed['observation_sha256']==launch.sha(launch.read(BASE/'runs/gate-eof'/ (CASE+'-observed.json'))))
    # Deliberate fixed negative input to the OUTER sender. Inner subprocess
    # reads the unchanged launcher file, whose RELEASE remains the real frame.
    launch.save=save_and_observe;launch.RELEASE=b''
    obs,domain,stderr,status=single.capture(root,config,pin,inputs,time.monotonic()+10,checker,launch)
    launch.save=original_save
    result=dict(format='guardian-gate-eof-result/1',expected_inner_exit_code=2,subject_executed='unknown',
        engineering_accepted=False,observation=obs,domain_sha256=launch.sha(launch.read(root/'domain.json')))
    require(obs['exit_code']==2 and obs['eof'] is True and obs['reaped'] is True and obs['stop_reason'] is None
        and not obs['cleanup_errors'] and domain['state']=='stopped_observed' and not list((root/'work').iterdir()))
    single.validate_domain(domain,launch.read(root/'namespace-observed.json'),launch.read(root/'release-intent.json'),
        dict(stdout=launch.read(root/'stdout'),stderr=stderr,status=status),pin=pin,
        operation_id=config['operation_id']+':'+CASE,case_id=CASE,release_frame=b'',parse=launch.parsed,
        expected_version='3',guardian_records={n:launch.read(root/n,16384) for n in single.GUARD_FILES},expires_at=config['expires_at'])
    require(launch.read(root/'stdout')==b'')
    require(all(launch.read(path,32*launch.LIMIT)==raw for path,raw in frozen.items()))
    result['subject_executed']=False
    original_save(root/'gate-result.json',launch.canonical(result))
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:raise SystemExit(2)
