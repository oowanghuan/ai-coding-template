"""One fixed Node attention16 selection after original container preflight; no HTTP/browser."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import sys
import time

ROOT=Path('/input')
NODE=Path('/usr/local/lib/python3.12/dist-packages/playwright/driver/node')
NODE_SHA='c8c5721679d8d1a09e9987e345d5f9a64899bb85f7a384783ba8a93e6e62348a'
ARGS=[str(NODE),'--jitless','/input/attention-harness.js']


def require(value,reason):
    if not value:raise ValueError(reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def frozen(pin):
    raw=(ROOT/'input-manifest.json').read_bytes();require(sha(raw)==pin,'manifest_changed')
    rows=json.loads(raw)['sha256'];require(all(sha((ROOT/name).read_bytes())==digest for name,digest in rows.items()),'input_changed')
    return rows


def main():
    require(len(sys.argv)==2 and sys.argv[0]=='/input/validation-harness.py' and re.fullmatch('[a-f0-9]{64}',sys.argv[1]),'fixed_entry')
    require(os.getpid()==1 and os.getuid()==os.getgid()==65534 and sys.platform=='linux' and sys.flags.isolated and sys.flags.dont_write_bytecode,'fixed_preflight_domain')
    pin=sys.argv[1];before=frozen(pin);contract=json.loads((ROOT/'suite-contract.json').read_bytes())
    require(contract['format']=='v4-exact-attention-contract/1' and len(contract['cases'])==len(set(contract['cases']))==16,'fixed_contract')
    require(NODE.is_file() and not NODE.is_symlink() and sha(NODE.read_bytes())==NODE_SHA and contract['node_path']==str(NODE) and contract['node_sha256']==NODE_SHA,'exact_cached_node_before_candidate')
    result=dict(format='v4-attention-validation-result/1',success=False,argv=ARGS,node_sha256=NODE_SHA,
        exit_code=None,child_reaped=False,cleanup_errors=[],input_hashes_unchanged=False,old_suites_executed=False,
        browser_executed=False,http_server_started=False,provider_live=False,original_host_volume_accessed=False)
    proc=None;out=bytearray();err=bytearray();tmp=set(os.listdir('/tmp'))
    try:
        proc=subprocess.Popen(ARGS,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            env=dict(PATH='/usr/bin:/bin',HOME='/tmp/home',LANG='C.UTF-8',LC_ALL='C.UTF-8'))
        deadline=time.monotonic()+20
        with selectors.DefaultSelector() as select:
            select.register(proc.stdout,selectors.EVENT_READ,out);select.register(proc.stderr,selectors.EVENT_READ,err)
            while select.get_map():
                require(time.monotonic()<deadline,'bounded_node_deadline')
                for key,_ in select.select(min(.2,max(0,deadline-time.monotonic()))):
                    block=os.read(key.fileobj.fileno(),16384)
                    if not block:select.unregister(key.fileobj)
                    else:key.data.extend(block)
                    require(len(out)<=131072 and len(err)<=16384,'bounded_original_node_output')
            result['exit_code']=proc.wait(timeout=max(.01,deadline-time.monotonic()))
        require(result['exit_code']==0,'actual_node_failure')
        rows=[json.loads(line) for line in out.decode().splitlines()]
        require(len(rows)==1,'one_original_attention_receipt');r=rows[0]
        require(r['format']=='v4-attention-exact-result/1' and r['success'] is True and r['expected']==contract['cases'],'exact_result_scope')
        require(r['count']==r['passed']==16 and r['failed']==0 and r['cases']==[dict(name=name,passed=True) for name in contract['cases']],'sixteen_actual_unique_results')
        require(r['original_summary']==dict(attention_checks=16,passed=16,failed=0,browser_layout_verified=False),'original_terminal_promise_summary')
        require(r['effects']==dict(fetch=0,storage=0,worker=0,xhr=0,console_old_tests=0) and r['old_console_cases_executed']==0 and r['browser_layout_verified'] is False,'no_extra_effects_or_claims')
        require(r['source_sha256']==contract['source_sha256'] and r['extraction']==contract['extraction'] and r['node_version']=='v24.22.1' and r['loads']==['assets/model.js','assets/demo.js','assets/app.js'],'exact_sources_and_loads')
        result['receipt']=r;result['input_hashes_unchanged']=frozen(pin)==before;result['success']=True
    except BaseException as error:
        result['error_type']=type(error).__name__;result['error_message']=str(error)[:2048]
    finally:
        if proc is not None:
            try:
                if proc.poll() is None:proc.kill()
                proc.wait(timeout=3);result['child_reaped']=True
            except BaseException as error:result['cleanup_errors'].append(type(error).__name__)
            for stream in (proc.stdout,proc.stderr):
                try:stream.close()
                except BaseException as error:result['cleanup_errors'].append(type(error).__name__)
        result['temporary_fixture_unchanged']=set(os.listdir('/tmp'))==tmp
        result['stdout_b64']=base64.b64encode(out).decode();result['stderr_b64']=base64.b64encode(err).decode()
        result['stdout_sha256']=sha(out);result['stderr_sha256']=sha(err)
        result['success']=result['success'] and result['child_reaped'] and not result['cleanup_errors'] and result['temporary_fixture_unchanged']
    print(json.dumps(result,sort_keys=True,separators=(',',':')),flush=True)
    if not result['success']:raise SystemExit(2)


if __name__=='__main__':main()
