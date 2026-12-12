"""Fixed Ubuntu metadata-only preflight; source prepared, not executed.

Run only through the exact reviewed stdin sender. No content reads, directory
listing, connections, process probes, writes, candidate imports or activation.
Absence of these fixed canary paths does not establish Store/task unused state.
"""
import json
import os
from pathlib import Path
import stat
import sys

PYTHON='/usr/bin/python3.14'
ROOT=Path('/home/ubuntu/.local/state/v4-setup/native-domain-canary-20261207')
PARENT=Path('/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice')
TARGETS=(('cgroup_parent',PARENT,'directory',True),
         ('evidence_parent',ROOT.parent,'directory',True),
         ('canary_root',ROOT,'absent',False),
         ('entry_intent',ROOT.parent/'native-domain-canary-20261207.intent.json','absent',False),
         ('canary_child',PARENT/'v4-native-canary-20261207','absent',False),
         ('canary_peer',PARENT/'v4-native-canary-20261207-peer','absent',False),
         ('dbus_socket',Path('/run/user/1000/bus'),'socket',True))


def kind(mode):
    if stat.S_ISLNK(mode):return 'symlink'
    if stat.S_ISDIR(mode):return 'directory'
    if stat.S_ISSOCK(mode):return 'socket'
    if stat.S_ISREG(mode):return 'regular'
    return 'other'


def metadata(path):
    try:info=path.lstat()
    except FileNotFoundError:return {'exists':False}
    except OSError as error:return {'exists':None,'error_type':type(error).__name__,'errno':error.errno}
    return dict(exists=True,device=info.st_dev,inode=info.st_ino,uid=info.st_uid,
                mode=stat.S_IMODE(info.st_mode),kind=kind(info.st_mode))


def inspect():
    rows={};ready=True
    for label,path,expected,required in TARGETS:
        # Only literal path ancestors: no enumeration or symlink traversal.
        parents=[];safe=True
        for parent in reversed(path.parents):
            observation=metadata(parent)
            parents.append({'path':str(parent),**observation})
            if observation.get('exists') is not True or observation.get('kind')!='directory':
                safe=False;break
        value=metadata(path) if safe else {'exists':None,'error_type':'ParentChainUnverified'}
        matches=safe and ((value.get('exists') is False) if expected=='absent'
                         else value.get('exists') is True and value.get('kind')==expected)
        ready=ready and matches
        rows[label]=dict(path=str(path),expected=expected,required=required,
                        parent_chain_verified=safe,parents=parents,observation=value,matches=matches)
    return dict(format='native-domain-canary-parent-preflight/1',state='observed',
                fixed_metadata_conditions_met=ready,paths=rows,candidate_execution=False,
                dbus_connected=False,store_checked=False,canary_slot_unused_verified=False,
                execution_admitted=False)


def main():
    if (sys.argv!=['-'] or sys.platform!='linux' or sys.executable!=PYTHON
        or os.getuid()!=1000 or os.geteuid()!=1000
        or not sys.flags.isolated or not sys.flags.no_site):
        raise ValueError('fixed isolated metadata entry required')
    result=inspect()
    print(json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False),flush=True)
    return 0 if result['fixed_metadata_conditions_met'] else 2


if __name__=='__main__':raise SystemExit(main())
