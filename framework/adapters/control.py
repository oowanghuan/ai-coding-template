"""Local bounded JSON-lines control entry for reviewed, prebound applications.

No network server, project-config imports, native login or automatic deployment.
The standalone entry has no bindings. A trusted host application supplies them
using the fixed factory; commands never supply paths, argv, credentials or grants.
"""
import argparse
import base64
import copy
import json
import sys

from .registry import AdapterRegistry
from .results import strict_json
from .runspec import ID
from .store_binding import StoreBinding

MAX_LINE = 65536


def json_data(value):
    """Never render provider bytes as terminal control sequences or commands."""
    if isinstance(value, bytes): return dict(encoding='base64', data=base64.b64encode(value).decode('ascii'))
    if isinstance(value, dict): return {k: json_data(v) for k,v in value.items()}
    if isinstance(value, (list,tuple)): return [json_data(v) for v in value]
    return value


class WorkerControl:
    """Own the supplied bound executors for this controller's lifetime.

    Bindings are trusted Python wiring, never user-request configuration. Request
    authority/prompt/model are fixed here; Store authority is rechecked at start.
    """
    def __init__(self, bindings):
        if not isinstance(bindings, dict) or len(bindings)>32: raise ValueError('bounded trusted binding map required')
        self._bindings = {}; domains=set(); stores=set()
        for name, value in bindings.items():
            if not isinstance(name,str) or not ID.fullmatch(name): raise ValueError('binding identifier')
            if not isinstance(value,dict) or set(value)!={'registry','adapter_id','authority','request'}:
                raise ValueError('exact trusted binding fields required')
            registry=value['registry'];identity=value['adapter_id']
            if not isinstance(registry,AdapterRegistry): raise ValueError('trusted registry required')
            descriptor,_,_,executor=registry._entry(identity)
            if executor is None or not isinstance(executor.reservations,StoreBinding):
                raise ValueError('fixed Store factory binding required')
            authority=copy.deepcopy(value['authority']);request=copy.deepcopy(value['request'])
            if authority!=executor.reservations.authority: raise ValueError('binding authority mismatch')
            proposal=registry.plan(identity,**request)
            if proposal['assignment_id']!=authority['assignment_id']: raise ValueError('binding request mismatch')
            domains.add(executor.launch_domain);stores.add(executor.reservations.store_id)
            self._bindings[name]=(registry,identity,executor,authority,request)
        if len(domains)>1 or len(stores)>1: raise ValueError('one project and shared launch domain required')

    def execute(self, command):
        if not isinstance(command,dict): raise ValueError('command object required')
        action=command.get('action')
        required={'inspect':{'action'},'dry-run':{'action','binding'},
            'start':{'action','binding','operation_id'},
            'status':{'action','binding','invocation_id'},'stop':{'action','binding','invocation_id'},
            'result':{'action','binding','invocation_id'},
            'checkpoint':{'action','binding','invocation_id','operation_id'}}
        if not isinstance(action,str) or action not in required: raise ValueError('unknown control action')
        optional={'completed','remaining','evidence_refs'} if action=='checkpoint' else set()
        if not required[action]<=set(command) or set(command)-required[action]-optional:
            raise ValueError('exact command fields required; execution configuration is not a command')
        if action=='inspect':
            return dict(format='worker-control/1',configuration='bound' if self._bindings else 'unconfigured',
                bindings=[dict(id=name,adapter=registry.describe(identity),work_package_id=request['work_package_id'],
                               assignment_id=authority['assignment_id'])
                          for name,(registry,identity,executor,authority,request) in sorted(self._bindings.items())])
        name=command['binding']
        if not isinstance(name,str) or name not in self._bindings: raise ValueError('unknown prebound task')
        registry,identity,executor,authority,request=self._bindings[name]
        if action=='dry-run':
            proposal=registry.plan(identity,**request);executor._verify_pins()
            admitted=executor.authorize(copy.deepcopy(authority),copy.deepcopy(proposal)) is True
            return dict(format='worker-control-preflight/1',binding=name,selection=proposal['selection'],
                work_package_id=proposal['work_package_id'],baseline_sha=proposal['baseline_sha'],
                stdin_sha256=proposal['stdin_sha256'],admissible_now=admitted,
                execution_authorized=False,process_started=False,
                reason=None if admitted else 'current authority or execution boundary unavailable')
        if action=='start':return registry.start(identity,operation_id=command['operation_id'],authority=authority,**request)
        invocation=command['invocation_id']
        if action=='checkpoint':return registry.checkpoint(identity,invocation,
            operation_id=command['operation_id'],**{k:command[k] for k in optional if k in command})
        return getattr(registry,action)(identity,invocation)

    def close(self):
        """Stop owned processes when the control stream ends; never release work."""
        executors={id(value[2]):value[2] for value in self._bindings.values()}
        observations=[]
        for executor in executors.values():
            with executor._mutex:
                owned=list(executor._live.items())
                for _,live in owned:live['stop'].set()
            for identity,live in owned:
                live['thread'].join(6)
                proc=live['process']
                if proc.poll() is None:
                    try:proc.kill();proc.wait(timeout=5)
                    except Exception:pass  # Unknown remains blocked, never rearmed.
                observations.append(dict(invocation_id=identity,owned_main_stopped=proc.poll() is not None,
                    supervisor_finished=not live['thread'].is_alive(),writer_stop_confirmed=False))
        return dict(event='control_closed',observations=observations,engineering_accepted=False)


def serve(control, source, output, *, max_requests=128):
    """Binary input stream, JSON text output; bounded requests, one writer.

    EOF/limit/transport errors stop owned children before this function returns.
    It is not a detached service. External callers must reconcile lost responses
    using original operation IDs, never automatically resubmit new actions.
    """
    if type(max_requests) is not int or not 1<=max_requests<=256: raise ValueError('request budget must be 1..256')
    def emit(value):output.write(json.dumps(json_data(value),ensure_ascii=True)+'\n');output.flush()
    try:
        for _ in range(max_requests):
            raw=source.readline(MAX_LINE+1)
            if not raw:break
            if len(raw)>MAX_LINE:
                emit(dict(ok=False,error='control line exceeds limit'));break
            try:
                command=strict_json(raw)
                result=control.execute(command)
            except (ValueError,OSError,KeyError,TypeError,RecursionError) as error:
                emit(dict(ok=False,error=str(error)[:512]));continue
            emit(dict(ok=True,result=result))
    finally:
        closed=control.close()
        try:emit(closed)
        except (OSError,ValueError):pass  # Cleanup still occurred if the pipe broke.
    return 0 if all(x['owned_main_stopped'] for x in closed['observations']) else 3


def main(argv=None, *, control=None, source=None, output=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['inspect','serve'])
    parser.add_argument('--max-requests',type=int,default=128)
    args=parser.parse_args(argv)
    control=control if control is not None else WorkerControl({})
    output=output if output is not None else sys.stdout
    if args.action=='inspect':
        output.write(json.dumps(control.execute({'action':'inspect'}))+'\n');output.flush();return 0
    return serve(control,source if source is not None else sys.stdin.buffer,output,max_requests=args.max_requests)


if __name__=='__main__':
    raise SystemExit(main())
