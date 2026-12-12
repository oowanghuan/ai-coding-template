"""Real local control stream and fixed workers under A01, no model sessions."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import test_factory as factory
import test_lifecycle as fixtures
from framework.adapters.control import WorkerControl, main, serve, MAX_LINE

PROGRAM="from pathlib import Path;import sys;Path('src/a').mkdir(exist_ok=True);p=Path('src/a/calls.txt');p.open('a').write('run\\n');sys.stdout.buffer.write(b'\\x1b[31mfixture')"


class ControlTests(unittest.TestCase):
    initial=factory.FactoryTests.initial
    state=factory.FactoryTests.state
    change=factory.FactoryTests.change
    result=factory.FactoryTests.result
    enable=factory.FactoryTests.enable
    event=factory.FactoryTests.event
    claim=factory.FactoryTests.claim
    stop_owned=factory.FactoryTests.stop_owned
    bound=factory.FactoryTests.bound
    start=factory.FactoryTests.start
    finish=factory.FactoryTests.finish
    prepare_factory=factory.FactoryTests.prepare_factory
    bind=factory.FactoryTests.bind

    def setUp(self):
        factory.FactoryTests.setUp(self)
        patch('framework.local.handoff.now',return_value=fixtures.AT).start()

    def setup_control(self,program=PROGRAM):
        job,d,options=self.prepare_factory(program=program);self.bind(job,d,options)
        binding=dict(registry=job['registry'],adapter_id='synthetic',authority=job['authority'],request=job['request'])
        return job,d,options,binding,WorkerControl({'task-a':binding})

    def test_inspect_and_dry_run_are_read_only_and_request_is_fixed(self):
        job,d,o,b,c=self.setup_control();before=self.store.path.read_bytes()
        b['request']['prompt']='changed caller prompt'
        self.assertEqual(c.execute({'action':'inspect'})['bindings'][0]['id'],'task-a')
        plan=c.execute({'action':'dry-run','binding':'task-a'})
        self.assertTrue(plan['admissible_now']);self.assertFalse(plan['execution_authorized'])
        self.assertEqual(plan['stdin_sha256'],hashlib.sha256(b'fixed task').hexdigest())
        self.assertEqual(before,self.store.path.read_bytes());self.assertFalse(list(job['journal'].glob('inv-*.json')))

    def test_commands_cannot_supply_execution_configuration(self):
        job,d,o,b,c=self.setup_control()
        for extra in ['argv','environment','authority','model','root','module','boundary_check']:
            with self.assertRaises(ValueError):c.execute(dict(action='start',binding='task-a',operation_id='run',**{extra:'untrusted'}))
        with self.assertRaises(ValueError):c.execute(dict(action='start',binding='unregistered',operation_id='run'))
        self.assertFalse(list(job['journal'].glob('inv-*.json')))

    def test_preflight_does_not_override_later_quota_fence(self):
        job,d,o,b,c=self.setup_control();self.assertTrue(c.execute(dict(action='dry-run',binding='task-a'))['admissible_now'])
        self.event('a','quota_limited')
        self.assertFalse(c.execute(dict(action='dry-run',binding='task-a'))['admissible_now'])
        with self.assertRaises(ValueError):c.execute(dict(action='start',binding='task-a',operation_id='run'))
        self.assertFalse(list(job['journal'].glob('inv-*.json')))

    def test_duplicate_json_keys_and_oversized_lines_fail_closed(self):
        job,d,o,b,c=self.setup_control();out=io.StringIO()
        self.assertEqual(serve(c,io.BytesIO(b'{"action":"inspect","action":"start"}\n'),out),0)
        self.assertFalse(json.loads(out.getvalue().splitlines()[0])['ok'])
        out=io.StringIO();serve(c,io.BytesIO(b'x'*(MAX_LINE+1)),out)
        self.assertFalse(json.loads(out.getvalue().splitlines()[0])['ok'])
        self.assertFalse(list(job['journal'].glob('inv-*.json')))

    def launch_entry(self,program=PROGRAM,max_requests=64):
        job,d,o,b,c=self.setup_control(program)
        if 'sleep' in program:job['request']['timeout_seconds']=10
        payload=dict(adapter=d,options={k:(str(v) if isinstance(v,Path) else v) for k,v in o.items()
            if k not in ('planner','classifier','boundary_check')},request=job['request'])
        paths=[p for p in sys.path if '/source' in p or '/deps' in p]
        code=("import sys\nsys.path[:0]="+repr(paths)+"\n"+
              "from framework.adapters.factory import bind_store_adapter\nfrom framework.adapters.registry import AdapterRegistry,synthetic_plan,synthetic_classify\n"+
              "from framework.adapters.control import WorkerControl,main\nfrom framework.local import store,handoff\nfrom framework.adapters import store_binding\n"+
              "store.now=handoff.now=store_binding.now=lambda:"+repr(fixtures.AT)+"\n"+
              "payload="+repr(payload)+"\nr=AdapterRegistry()\n"+
              "bind_store_adapter(r,payload['adapter'],planner=synthetic_plan,classifier=synthetic_classify,boundary_check=lambda manifest:True,**payload['options'])\n"+
              "control=WorkerControl({'task-a':dict(registry=r,adapter_id='synthetic',authority=payload['options']['authority'],request=payload['request'])})\n"+
              "raise SystemExit(main(control=control))\n")
        script=self.root/'fixed-control-entry.py';script.write_text(code)
        proc=subprocess.Popen(['/usr/bin/python3','-I','-B','-S',str(script),'serve','--max-requests',str(max_requests)],
            cwd=self.root,env={'PATH':'/usr/bin:/bin'},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        def cleanup():
            if proc.poll() is None:
                proc.stdin.close()
                try:proc.wait(timeout=12)
                except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
            for pipe in (proc.stdin,proc.stdout,proc.stderr):pipe.close()
        self.addCleanup(cleanup)
        return job,proc,script

    def read(self,proc):
        self.assertTrue(select.select([proc.stdout],[],[],20)[0],'control response timeout')
        raw=proc.stdout.readline();self.assertTrue(raw,'control exited without response')
        self.assertNotIn(b'\x1b',raw)
        return json.loads(raw)

    def exchange(self,proc,command):
        proc.stdin.write(json.dumps(command).encode()+b'\n');proc.stdin.flush()
        return self.read(proc)

    def test_real_control_stream_roundtrip_and_preservation(self):
        job,proc,script=self.launch_entry();transcript=[]
        def call(action,**kwargs):
            command=dict(action=action,**({} if action=='inspect' else {'binding':'task-a'}),**kwargs)
            response=self.exchange(proc,command);transcript.append(dict(command=command,response=response));self.assertTrue(response['ok'],response);return response['result']
        call('inspect');self.assertTrue(call('dry-run')['admissible_now'])
        record=call('start',operation_id='entry-run');identity=record['invocation_id']
        for _ in range(25):
            status=call('status',invocation_id=identity)
            if status['state'] not in ('running','launch_intent'):break
            time.sleep(.05)
        self.assertEqual(status['exit_code'],0)
        result=call('result',invocation_id=identity)
        self.assertEqual(base64.b64decode(result['stdout']['data']),b'\x1b[31mfixture')
        self.assertEqual(call('start',operation_id='entry-run')['invocation_id'],identity)
        cp=call('checkpoint',invocation_id=identity,operation_id='entry-checkpoint',remaining=['review'])
        self.assertFalse(cp['recovery_ready']);self.assertFalse(cp['engineering_accepted'])
        self.assertEqual(cp,call('checkpoint',invocation_id=identity,operation_id='entry-checkpoint',remaining=['review']))
        proc.stdin.close();closed=self.read(proc);self.assertEqual(closed['event'],'control_closed');self.assertEqual(proc.wait(timeout=5),0)
        self.assertEqual((job['cwd']/'src/a/calls.txt').read_text(),'run\n')
        dest=Path(os.environ['V4_UNSTARTED_EVIDENCE'])/'control-entry';dest.mkdir(parents=True,exist_ok=True)
        (dest/'transcript.json').write_text(json.dumps(transcript,indent=2)+'\n');(dest/'fixed-driver.py.txt').write_bytes(script.read_bytes())
        print(json.dumps({'control_entry':dict(real_python_entry=True,worker_runs=1,commands=len(transcript),
            process_exit_code=0,provisional_checkpoint=True,recovery_ready=False,native_model_calls=0)}),flush=True)

    def test_real_entry_eof_stops_owned_worker(self):
        job,proc,script=self.launch_entry('import time;time.sleep(10)')
        response=self.exchange(proc,dict(action='start',binding='task-a',operation_id='long'))
        self.assertTrue(response['ok']);proc.stdin.close();closed=self.read(proc)
        self.assertEqual(len(closed['observations']),1);self.assertTrue(closed['observations'][0]['owned_main_stopped'])
        self.assertFalse(closed['observations'][0]['writer_stop_confirmed']);self.assertEqual(proc.wait(timeout=5),0)

    def test_request_budget_stops_owned_worker_without_another_command(self):
        job,proc,script=self.launch_entry('import time;time.sleep(10)',max_requests=1)
        self.assertTrue(self.exchange(proc,dict(action='start',binding='task-a',operation_id='limited'))['ok'])
        closed=self.read(proc);self.assertTrue(closed['observations'][0]['owned_main_stopped'])
        self.assertEqual(proc.wait(timeout=5),0)

    def test_output_pipe_failure_still_stops_owned_worker(self):
        job,d,o,b,c=self.setup_control('import time;time.sleep(10)')
        class Broken:
            def write(self,value):raise BrokenPipeError('fixture disconnected reader')
            def flush(self):pass
        command=json.dumps(dict(action='start',binding='task-a',operation_id='broken')).encode()+b'\n'
        with self.assertRaises(BrokenPipeError):serve(c,io.BytesIO(command),Broken())
        self.assertFalse(job['executor']._live)
        record=json.loads(next(job['journal'].glob('inv-*.json')).read_text())
        self.assertIsNotNone(record['exit_code']);self.assertFalse(record['writer_stop_confirmed'])

    def test_standalone_entry_has_no_automatic_executor(self):
        out=io.StringIO();self.assertEqual(main(['inspect'],output=out),0)
        self.assertEqual(json.loads(out.getvalue())['configuration'],'unconfigured')
        out=io.StringIO();command=b'{"action":"start","binding":"task-a","operation_id":"run"}\n'
        self.assertEqual(main(['serve'],source=io.BytesIO(command),output=out),0)
        self.assertFalse(json.loads(out.getvalue().splitlines()[0])['ok'])
