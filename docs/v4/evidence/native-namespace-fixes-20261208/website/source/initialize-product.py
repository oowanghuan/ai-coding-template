"""SOURCE ONLY: fixed trusted caller for original product installation APIs.

Future reviewed invocation uses phase + exact external manifest hash. No default
setup, Owner decision, auth/quota observation, worker identity or grant is made.
Product installation/startup journals remain the only operation provenance; this
caller never repairs partial files, retries with new IDs, or writes Store state.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time
from datetime import datetime,timezone

BASE=Path('/home/ubuntu/.local/state/v4-setup/native-first-delivery-20261207')
CONTROL=BASE/'control'
ENTRY_SHA='daa730171e63fa3a5851ae04a9aa339f04d146549b4168d6c158fce823405d02'
SOURCE_SHA='f33da874aee5a76e7f6dd67e6c8cc711d589b70e26e5ffc276adb93cadbf694f'
DEPENDENCIES_SHA='c118a8ae6688c1da96a368ee839d9ef2c6dd29f0dbc22591f2f2abeee4d826ad'
PYTHON_SHA='b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700'
PHASES={'prepare':{'setup.json'},'apply':{'setup.json'},'resources':{'setup.json','startup-requests.json','resource-observation.json'}}
HASH=re.compile(r'[0-9a-f]{64}\Z')

def require(v):
    if not v:raise ValueError('original fixed product installation unresolved')
def digest(b):return hashlib.sha256(b).hexdigest()
def stamp(s):return datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()
def bounded_entry(path,limit):
    # Before importing even the fixed standalone stdlib guard, nofollow regular
    # original bytes and fixed hash must be established.
    import stat
    for parent in (path.parent,*path.parent.parents):
        info=parent.lstat();require(stat.S_ISDIR(info.st_mode) and info.st_uid in (0,1000) and not info.st_mode&0o022)
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        info=os.fstat(fd);require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid in (0,1000)
            and not info.st_mode&0o022 and info.st_size<=limit)
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(limit+1)
        identity=lambda s:(s.st_dev,s.st_ino,s.st_uid,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        require(len(raw)==info.st_size and identity(info)==identity(os.fstat(fd))==identity(path.lstat()));return raw
    finally:os.close(fd)

def python_namespace_contract(uid_map, gid_map, mountinfo):
    """Only the actual fixed single-ID map and RO Python bind, not generic overflow ownership."""
    def mapped(raw):
        require(type(raw) is bytes and 0 < len(raw) <= 4096)
        rows = raw.decode('ascii').splitlines()
        require(len(rows) == 1)
        fields = rows[0].split()
        require(len(fields) == 3 and all(x.isascii() and x.isdecimal() for x in fields))
        return [int(x) for x in fields]
    require(mapped(uid_map) == mapped(gid_map) == [1000, 0, 1])
    require(type(mountinfo) is bytes and 0 < len(mountinfo) <= 1048576)
    rows = mountinfo.decode('ascii').splitlines();require(len(rows) <= 4096)
    matches = []
    for row in rows:
        parts = row.split(' - ');require(len(parts) == 2)
        left, right = parts[0].split(), parts[1].split()
        require(len(left) >= 6 and len(right) == 3)
        if left[4] == '/usr/bin/python3.14':
            options = left[5].split(',')
            require('ro' in options and 'rw' not in options)
            matches.append(row)
    require(len(matches) == 1)


def fixed_python():
    """Read exactly the pinned binary; ordinary source readers retain their owner checks.

    Outer deployment still verifies host root ownership. The sole extra case is
    the measured original user namespace's unmapped host owner, independently
    bound to the literal RO mount and the complete installed binary SHA.
    """
    import stat
    path = Path('/usr/bin/python3.14');limit = 32 * 1024 * 1024
    for parent in (path.parent, *path.parent.parents):
        info = parent.lstat()
        require(stat.S_ISDIR(info.st_mode) and info.st_uid in (0, 1000) and not info.st_mode & 0o022)
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o022
                and 0 < info.st_size <= limit and info.st_uid in (0, 1000, 65534))
        with os.fdopen(fd, 'rb', closefd=False) as stream:raw = stream.read(limit + 1)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_uid, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        require(len(raw) == info.st_size and identity(info) == identity(os.fstat(fd)) == identity(path.lstat())
                and hashlib.sha256(raw).hexdigest() == PYTHON_SHA)
        if info.st_uid == 65534:
            def proc(name, maximum):
                require(name in ('uid_map', 'gid_map', 'mountinfo'))
                handle = os.open('/proc/self/' + name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
                try:
                    require(stat.S_ISREG(os.fstat(handle).st_mode))
                    with os.fdopen(handle, 'rb', closefd=False) as stream:value = stream.read(maximum + 1)
                    require(len(value) <= maximum);return value
                finally:os.close(handle)
            python_namespace_contract(proc('uid_map', 4096), proc('gid_map', 4096), proc('mountinfo', 1048576))
            require(identity(info) == identity(os.fstat(fd)) == identity(path.lstat()))
        return raw
    finally:os.close(fd)


def main(phase,pin):
    require(phase in PHASES and HASH.fullmatch(pin) and sys.platform=='linux' and os.getuid()==os.geteuid()==1000
        and sys.version_info[:2]==(3,14) and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode)
    require(digest(fixed_python())==PYTHON_SHA)
    entry_path=CONTROL/'website-entry-r2.py';require(digest(bounded_entry(entry_path,65536))==ENTRY_SHA)
    spec=importlib.util.spec_from_file_location('fixed_website_source_guards',entry_path)
    entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(entry)
    require(digest(bounded_entry(entry_path,65536))==ENTRY_SHA)
    manifest_path=CONTROL/('installation-prepare-r2.json' if phase=='prepare' else 'installation-'+phase+'.json');raw=entry.read(manifest_path,65536)
    require(digest(raw)==pin);value=entry.parse(raw)
    require(type(value) is dict and set(value)=={'format','phase','caller_sha256','inputs_sha256','plan_sha256','created_at','expires_at'}
        and value['format']=='native-website-install-invocation/1' and value['phase']==phase
        and value['caller_sha256']==digest(entry.read(Path(__file__).absolute(),65536))
        and type(value['inputs_sha256']) is dict and set(value['inputs_sha256'])==PHASES[phase]
        and all(type(v) is str and HASH.fullmatch(v) for v in value['inputs_sha256'].values())
        and (type(value['plan_sha256']) is str and HASH.fullmatch(value['plan_sha256']) if phase=='apply' else value['plan_sha256'] is None))
    require(0<stamp(value['expires_at'])-stamp(value['created_at'])<=300)
    def current():require(stamp(value['created_at'])<=time.time()<stamp(value['expires_at']) and entry.read(manifest_path,65536)==raw)
    current()
    inputs={name:entry.read(CONTROL/name,65536) for name in PHASES[phase]}
    require(all(digest(data)==value['inputs_sha256'][name] for name,data in inputs.items()))
    entry.frozen_tree(entry.SOURCE,SOURCE_SHA,'website-source-pins-r2.json',('framework','scripts','schemas','templates','apps'))
    entry.frozen_tree(entry.DEPS,DEPENDENCIES_SHA,'website-dependency-pins.json',
        ('attr','attrs','jsonschema','jsonschema_specifications','referencing','rpds','typing_extensions.py',
         'attrs-25.4.0.dist-info','jsonschema-4.19.2.dist-info','jsonschema_specifications-2023.12.1.dist-info',
         'referencing-0.36.2.dist-info','rpds_py-0.27.1.dist-info','typing_extensions-4.15.0.dist-info'))
    # Only reviewed original product and actual125 cp314 payload; never ambient site.
    sys.path[:0]=[str(entry.DEPS),str(entry.SOURCE)]
    from framework.lite import native_install,native_startup
    current()
    kwargs=dict(original_setup_bytes=inputs['setup.json'],expected_sha256=value['inputs_sha256']['setup.json'])
    if phase=='prepare':result=native_install.prepare_native_install(**kwargs)
    elif phase=='apply':result=native_install.apply_native_install(**kwargs,plan_sha256=value['plan_sha256'])
    else:
        result=native_startup.apply_native_startup(original_setup_bytes=inputs['setup.json'],
            setup_sha256=value['inputs_sha256']['setup.json'],original_requests_bytes=inputs['startup-requests.json'],
            requests_sha256=value['inputs_sha256']['startup-requests.json'],resource_observation_bytes=inputs['resource-observation.json'],
            resource_observation_sha256=value['inputs_sha256']['resource-observation.json'])
    current();require(all(entry.read(CONTROL/name,65536)==data for name,data in inputs.items()))
    out=entry.canonical(dict(format='native-website-install-observation/1',phase=phase,manifest_sha256=pin,
        original_result=result,website_started=False,task_grant_created=False,provider_called=False,engineering_accepted=False))
    require(len(out)<=4*1024*1024);sys.stdout.buffer.write(out+b'\n');sys.stdout.buffer.flush()
    return 0

if __name__=='__main__':
    try:
        require(len(sys.argv)==3);raise SystemExit(main(sys.argv[1],sys.argv[2]))
    except Exception as error:
        print(json.dumps(dict(format='native-website-install-observation/1',state='unknown',error_type=type(error).__name__,original_provenance_retained=True)))
        raise SystemExit(2)
