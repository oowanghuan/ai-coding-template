"""Fixed Node DOM/client fixtures only, after original isolated preflight.

Never imported on host. No browser, provider, SSH, actual native process or task
acceptance. Node is an image dependency pinned before every isolated invocation.
"""
from pathlib import Path
import hashlib
import json
import os
import re
import selectors
import signal
import stat
import subprocess
import sys
import time
import traceback

ROOT=Path('/input')
NODE=Path('/usr/local/lib/python3.12/dist-packages/playwright/driver/node')
NODE_SHA='c8c5721679d8d1a09e9987e345d5f9a64899bb85f7a384783ba8a93e6e62348a'
SUITES = ('flow', 'execution', 'quality', 'native', 'completion')

def require(value,reason):
    if not value:raise ValueError(reason)

def sha(raw):return hashlib.sha256(raw).hexdigest()

def frozen(pin):
    raw=(ROOT/'input-manifest.json').read_bytes();require(sha(raw)==pin,'manifest_changed')
    value=json.loads(raw);require(value['format']=='v4-native-completion-js-inputs/1','manifest_format')
    observed={}
    for name,expected in value['sha256'].items():
        p=ROOT/name;s=p.lstat()
        require(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=262144,'fixed_input_shape')
        observed[name]=sha(p.read_bytes());require(observed[name]==expected,'input_changed')
    require({p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file()}==set(observed)|{'input-manifest.json'},'unexpected_input')
    return observed

def group_present(group):
    try:os.killpg(group,0);return True
    except ProcessLookupError:return False

def node_case(name,deadline):
    require(NODE.is_file() and not NODE.is_symlink() and sha(NODE.read_bytes())==NODE_SHA,'actual_installed_node_pin')
    argv=[str(NODE),'--jitless','/input/node-validation-adapter.cjs',name]
    limit=min(deadline,time.monotonic()+30);require(limit>time.monotonic(),'suite_deadline')
    row=dict(suite=name,argv=argv,node_sha256=NODE_SHA,state='intent',exit_code=None,stdout='',stderr='',truncated=False,process_group_cleanup=False)
    out,err=bytearray(),bytearray();proc=None
    try:
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            start_new_session=True,close_fds=True,env=dict(PATH='/usr/bin:/bin',HOME='/tmp/home',LANG='C.UTF-8'))
        row['pid']=proc.pid
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout,selectors.EVENT_READ,out);selector.register(proc.stderr,selectors.EVENT_READ,err)
            while selector.get_map():
                remaining=limit-time.monotonic();require(remaining>0,'node_original_deadline')
                for key,_ in selector.select(min(.1,remaining)):
                    block=os.read(key.fileobj.fileno(),16384)
                    if not block:selector.unregister(key.fileobj)
                    else:
                        bound=65536 if key.data is out else 32768
                        room=max(0,bound-len(key.data));key.data.extend(block[:room])
                        if len(block)>room:row['truncated']=True;raise ValueError('bounded_node_stream')
            remaining=limit-time.monotonic();require(remaining>0,'node_wait_deadline')
            row['exit_code']=proc.wait(timeout=remaining)
            require(time.monotonic()<=limit,'node_completed_after_deadline')
        row['state']='returned'
    except BaseException as error:
        row.update(state='unknown_or_failed',error_type=type(error).__name__,error=str(error)[:300])
    finally:
        if proc is not None:
            try:
                if group_present(proc.pid):
                    os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:pass
                    if group_present(proc.pid):os.killpg(proc.pid,signal.SIGKILL)
                proc.wait(timeout=2)
                # Reap only this container PID1's adopted children.
                for _ in range(256):
                    try:pid,_=os.waitpid(-1,os.WNOHANG)
                    except ChildProcessError:break
                    if pid==0:break
                row['process_group_cleanup']=not group_present(proc.pid)
            except BaseException as error:row['cleanup_error_type']=type(error).__name__
            for stream in (proc.stdout,proc.stderr):
                try:stream.close()
                except BaseException:pass
        row.update(stdout=out.decode('utf-8',errors='replace'),stderr=err.decode('utf-8',errors='replace'),
            stdout_sha256=sha(out),stderr_sha256=sha(err),stdout_bytes=len(out),stderr_bytes=len(err))
    return row

def main():
    report=dict(format='v4-native-completion-js/1',status='failed',suite_count=0,suites=[],
        new_unique_count=0,regression_unique_count=0,unique_test_count=0,evaluation_count=0,repeated_baseline_count=0,
        input_hashes_unchanged=False,cleanup_confirmed=False,browser_execution=False,http_execution=False,
        provider_live=False,ssh_execution=False,native_task_execution=False,installation_performed=False,
        execution_admitted=False,engineering_accepted=False,actual_engine='Node',node_sha256=NODE_SHA)
    before=None;tmp_before=None
    try:
        require(sys.platform=='linux' and os.getpid()==1 and os.geteuid()==65534 and sys.flags.isolated and sys.flags.dont_write_bytecode,'isolated_entry')
        require(len(sys.argv)==2 and sys.argv[0]=='/input/js-validation-harness.py' and re.fullmatch('[0-9a-f]{64}',sys.argv[1]),'fixed_argv')
        before=frozen(sys.argv[1]);tmp_before=set(os.listdir('/tmp'))
        require(sorted(p for p in os.listdir('/proc') if p.isdigit())==['1'],'initial_owned_process_set')
        contract=json.loads((ROOT/'suite-contract.json').read_bytes())
        require(contract['format']=='v4-native-completion-js-suites/1' and tuple(row['id'] for row in contract['suites'])==SUITES,'suite_contract')
        seen={};evaluations=0;deadline=time.monotonic()+120
        for spec in contract['suites']:
            row=node_case(spec['id'],deadline);report['suites'].append(row);report['suite_count']=len(report['suites'])
            require(row['state']=='returned' and row['exit_code']==0 and not row['truncated'] and row['process_group_cleanup'],'node_case_failed')
            records=[json.loads(line) for line in row['stdout'].splitlines() if line.startswith('{')]
            runtime=[r for r in records if r.get('format')=='v4-native-completion-js-engine/1']
            require(len(runtime)==1 and runtime[0]['engine']=='Node' and runtime[0]['platform']=='linux' and runtime[0]['arch']=='arm64' and runtime[0]['suite']==spec['id'],'actual_engine')
            row['runtime']=runtime[0];row['receipts']={}
            require(len(records)==1+len(spec['receipts']),'unexpected_receipt')
            for key,count in spec['receipts'].items():
                observed=[r for r in records if key in r]
                require(len(observed)==1 and type(observed[0][key]) is int and observed[0][key]==count and
                    type(observed[0]['passed']) is int and observed[0]['passed']==count and observed[0]['failed']==0,'exact_passed_suite')
                row['receipts'][key]=observed[0];evaluations+=count
                if key in seen:require(key=='console_checks' and seen[key]==count,'unexpected_duplicate_suite')
                seen[key]=count
            row['passed']=True
            require(frozen(sys.argv[1])==before,'input_change_after_suite')
        require(set(seen)==set(contract['unique_receipts']),'missing_unique_suite')
        require(seen==contract['unique_receipts'],'count_mismatch')
        report.update(status='passed',new_unique_count=seen['native_completion_checks'],
            regression_unique_count=sum(v for k,v in seen.items() if k != 'native_completion_checks'),
            unique_test_count=sum(seen.values()),evaluation_count=evaluations,repeated_baseline_count=evaluations-sum(seen.values()))
        require((report['new_unique_count'],report['regression_unique_count'],report['unique_test_count'],report['evaluation_count'],report['repeated_baseline_count'])==(6,56,62,62,0),'deduplicated_counts')
    except BaseException as error:
        report.update(error_type=type(error).__name__,failure_traceback=''.join(traceback.format_exception(type(error),error,error.__traceback__))[:16384])
    finally:
        try:
            report['input_hashes_unchanged']=before is not None and frozen(sys.argv[1])==before
            report['cleanup_confirmed']=tmp_before is not None and set(os.listdir('/tmp'))==tmp_before and sorted(n for n in os.listdir('/proc') if n.isdigit())==['1'] and all(r.get('process_group_cleanup') for r in report['suites'])
        except BaseException as error:report['cleanup_error_type']=type(error).__name__
    raw=json.dumps(report,sort_keys=True,separators=(',',':'),ensure_ascii=False)
    require(len(raw.encode())<=768*1024,'bounded_report');print(raw,flush=True)
    return 0 if report['status']=='passed' and report['input_hashes_unchanged'] and report['cleanup_confirmed'] else 1

if __name__=='__main__':raise SystemExit(main())
