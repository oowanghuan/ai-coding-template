"""Fixed native task composition using the existing Store-bound invocation.

SOURCE only. A trusted reviewed Ubuntu deployment must supply the fixed launcher
and protected invocation roots. Construction is not admission; no default launcher,
SSH, provider discovery, authentication, grant, independent checker or retry.
The original ProcessExecutor/StoreBinding owns launch intent and unknown state.
Main-process exit never establishes an all-writer fence or Store acceptance.
"""
import copy
import hashlib
from pathlib import Path
import re

from framework.adapters.invocation import ProcessExecutor
from framework.adapters.store_binding import StoreBinding
from framework.adapters.runspec import bounded_run_request
from framework.core.protocol import timestamp
from framework.local import lifecycle
from framework.local.launch_driver import no_links
from framework.local.runner import prepare, verify_workspace
from framework.local.storage import fingerprint
from framework.local.store import Store, find, now
from framework.lite.native_task import PROFILE, PATHS, PROMPT, ARTIFACT

HASH = re.compile(r'[0-9a-f]{64}\Z')

def require(value):
    if not value: raise ValueError('fixed native binding or observation rejected')

def digest(raw):return hashlib.sha256(raw).hexdigest()

def validate_native_transition(previous, current):
    """Append-only original launch/capture and explicit completion evolution."""
    from framework.lite.native_capture import validate_transition
    from framework.lite.native_completion import transition
    from framework.lite.native_check_driver import transition as checker_transition
    formats=('console-native-execution/1','console-native-execution/2','console-native-execution/3')
    require(type(current) is dict and current.get('format') in formats)
    if previous is not None:
        require(previous.get('format') in formats and formats.index(current['format'])>=formats.index(previous['format']))
        keys = set(current) - {'format','operations','observation','completion','checker'}
        require(keys == set(previous) - {'format','operations','observation','completion','checker'}
                and all(previous[k] == current[k] for k in keys))
        old, new = previous['operations'], current['operations']
        require(len(old) <= len(new) <= len(old)+1)
        for i,row in enumerate(old):
            require(row['step'] == new[i]['step'] and row['request'] == new[i]['request'])
            if row['observed']: require(row == new[i])
            else: require(i == len(old)-1 and len(old) == len(new))
        if len(new) > len(old): require(not new[-1]['observed'] and new[-1]['receipt_sha256'] is None)
    validate_transition(None if previous is None else previous['observation'],current['observation'])
    transition(None if previous is None else previous.get('completion'),current.get('completion'))
    checker_transition(None if previous is None else previous.get('checker'),current.get('checker'))

class UbuntuNativeLauncher:
    """Concrete trusted composition, executed on the admitted node with its Store.

    argv/environment/pins are selected by the trusted deployment, NEVER browser
    JSON. They must name the separately reviewed exact native boundary for the
    NEW fixed prompt. Original baseline scripts have different roots and are
    not silently reused. A transport to this node must preserve original IDs;
    this class is not an SSH implementation or a claimed remote stop observer.
    """
    def __init__(self, *, project_root, host_id, selection, argv, environment,
                 pinned_files, journal_root, reservation_root):
        self.project_root=no_links(project_root,directory=True)
        self.host_id=host_id;self.selection=copy.deepcopy(selection)
        require(type(host_id) is str and host_id and type(selection) is dict)
        require(selection.get('agent_tool')=='codex' and selection.get('adapter_id')=='codex')
        require(type(argv) in (list,tuple) and argv and all(type(x) is str and '\0' not in x for x in argv))
        require(type(environment) is dict and all(type(k) is str and type(v) is str for k,v in environment.items()))
        require(type(pinned_files) is dict and argv[0] in pinned_files and all(type(v) is str and HASH.fullmatch(v) for v in pinned_files.values()))
        self.argv=tuple(argv);self.environment=dict(environment);self.pins=dict(pinned_files)
        self.journal_root=no_links(journal_root,directory=True)
        self.reservation_root=no_links(reservation_root,directory=True)
        for protected in (self.journal_root,self.reservation_root):
            require(protected!=self.project_root and protected not in self.project_root.parents and self.project_root not in protected.parents)
        self.binding=fingerprint(dict(project_root=str(self.project_root),host_id=host_id,selection=selection,
            argv=self.argv,environment=environment,pins=pinned_files,journal_root=str(self.journal_root),
            reservation_root=str(self.reservation_root),prompt_sha256=digest(PROMPT.encode())))
        self.cgroup_deployment=None

    @classmethod
    def from_cgroup_deployment(cls, *, project_root, host_id, selection, deployment):
        """Trusted product composition, disabled until exact protected deployment.

        Uses the SAME launcher/ProcessExecutor as the existing native flow.
        No browser-supplied paths, PID, flags or permission booleans. Registration
        waits for the original claim; expiry is copied from its original grant.
        This constructor does not install files, create a cgroup, or grant live
        execution admission. Actual boundary canaries remain independently due.
        """
        from framework.adapters import native_cgroup as boundary
        require(type(deployment) is dict and set(deployment)=={
            'operation_id','parent_identity','review_sha256','wrapper_sha256'})
        require(type(deployment['operation_id']) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}',deployment['operation_id']))
        require(all(type(deployment[k]) is str and HASH.fullmatch(deployment[k])
                    for k in ('review_sha256','wrapper_sha256')))
        parent=deployment['parent_identity']
        require(type(parent) is dict and set(parent)=={'device','inode'}
            and all(type(v) is int and v>0 for v in parent.values()))
        pins={boundary.PYTHON:boundary.PYTHON_SHA,str(boundary.WRAPPER):deployment['wrapper_sha256'],
              str(boundary.REVIEW):deployment['review_sha256'],**boundary.BINARY_PINS}
        value=cls(project_root=project_root,host_id=host_id,selection=selection,
            argv=[boundary.PYTHON,'-I','-B','-S',str(boundary.WRAPPER),'REGISTERED_AT_ORIGINAL_BIND'],
            environment=boundary.CLI_ENV,pinned_files=pins,
            journal_root=boundary.BASE/'invocations',reservation_root=boundary.BASE/'reservations')
        value.cgroup_deployment=copy.deepcopy(deployment)
        value.binding=fingerprint(dict(format='native-cgroup-composition/1',base_binding=value.binding,
                                       deployment=value.cgroup_deployment))
        return value

    @classmethod
    def from_user_service_deployment(cls, *, project_root, host_id, selection, deployment):
        """Explicit v2: same product launcher with an original service generation.

        No v1 configuration or receipt is upgraded. The separately admitted
        service caller supplies the original four layout records; this method
        creates no service, approval or worker and does not establish isolation.
        """
        from framework.adapters import native_cgroup as boundary
        require(type(deployment) is dict and set(deployment)=={
            'operation_id','parent_identity','review_sha256','wrapper_sha256','service'})
        boundary.service_identity(deployment['service'])
        require(boundary.exact(deployment['parent_identity'],deployment['service']['unit_identity']))
        value=cls.from_cgroup_deployment(project_root=project_root,host_id=host_id,selection=selection,
            deployment={k:v for k,v in deployment.items() if k!='service'})
        value.cgroup_deployment=copy.deepcopy(deployment)
        value.pins.update({str(boundary.SERVICE_RECORDS/(name+'.json')):pin
            for name,pin in deployment['service']['records_sha256'].items()})
        value.binding=fingerprint(dict(format='native-cgroup-composition/2',base_binding=value.binding,
            deployment=value.cgroup_deployment))
        return value

    def _cgroup_configuration(self, state, authority, cwd):
        from framework.adapters import native_cgroup as boundary
        assignment=find(state['snapshot']['assignments'],authority['assignment_id'])
        wp=find(state['snapshot']['work_packages'],assignment['wp_ref'])
        grant=find(state['snapshot']['authorizations'],wp['authorization_ref'])
        require(wp['kind']=='code' and wp['allowed_paths']==PATHS and not wp['external_effects']
            and assignment['allowed_paths']==PATHS and assignment['workspace_id']==authority['workspace_id'])
        service=self.cgroup_deployment.get('service')
        if service is not None:boundary.service_live(service)
        value=dict(format='native-cgroup-launch/'+('2' if service is not None else '1'),authority=copy.deepcopy(authority),workspace=str(cwd),
            selection=copy.deepcopy(self.selection),work_package_id=wp['id'],baseline_sha=assignment['base_sha'],
            prompt_sha256=digest(PROMPT.encode()),expires_at=grant['expires_at'],**self.cgroup_deployment)
        raw=boundary.canonical(value)
        args=boundary.executor_configuration(raw)
        # Original registration is immutable. Restoration may read identical
        # bytes but cannot renew expiry, change identity, or replace unknowns.
        if boundary.CONFIG.exists() or boundary.CONFIG.is_symlink():
            require(boundary.read_regular(boundary.CONFIG)==raw)
        else:
            require(timestamp(now())<timestamp(grant['expires_at']))
            if service is not None:require(timestamp(now())<timestamp(service['expires_at']))
            require(boundary.sha(boundary.read_regular(boundary.REVIEW))==value['review_sha256'])
            boundary.save_new(boundary.CONFIG.parent,boundary.CONFIG.name,value)
        return args

    def bind(self, *, authority, actor):
        state=Store(self.project_root).inspect()['state']
        workspace=state['workspaces'][authority['workspace_id']]
        cwd=verify_workspace(self.project_root,workspace)
        worker=find(state['snapshot']['workers'],find(state['snapshot']['assignments'],authority['assignment_id'])['worker_ref'])
        require(worker['host_ref']==self.host_id)
        args=None if self.cgroup_deployment is None else self._cgroup_configuration(state,authority,cwd)
        reservation=StoreBinding(project_root=self.project_root,reservation_root=self.reservation_root,
            actor=actor,authority=authority,selection=self.selection,cwd=cwd)
        extra={}
        if args is not None:
            from framework.adapters.native_cgroup import NativeCgroupStopController, read_regular, CONFIG
            extra['native_scope']=NativeCgroupStopController(read_regular(CONFIG))
        return ProcessExecutor(selection=self.selection,argv=self.argv if args is None else args['argv'],cwd=cwd,
            environment=self.environment if args is None else args['environment'],
            journal_root=self.journal_root,pinned_files=self.pins if args is None else args['pinned_files'],authorize=reservation.authorize,
            launch_reservations=reservation,**extra)



class ConsoleNativeExecution:
    """Original bootstrap v2 provenance; no second task state store."""
    def __init__(self, *, root, flow_inputs, flow_status, original, preserve):
        self.root=Path(root);self.store=Store(root);self._flow_inputs=flow_inputs;self._flow_status=flow_status
        self._preserve=preserve;self.inputs=copy.deepcopy(original);self.launcher=None;self.executor=None;self._blocked=False
        self.capture_bridge=None
        self.completion=None
        self.check_driver=None
        if original is not None:self._shape()

    def _shape(self):
        v=self.inputs
        require(type(v) is dict and v.get('format') in ('console-native-execution/1','console-native-execution/2','console-native-execution/3'))
        require(set(v)=={'format','handle','wp_id','registration_sha256','authorization_sha256','config','operations','observation'}
                | ({'completion'} if v['format']!='console-native-execution/1' else set())
                | ({'checker'} if v['format']=='console-native-execution/3' else set()))
        if v['format']=='console-native-execution/3':
            from framework.lite.native_check_driver import validate as validate_checker
            validate_checker(v['checker'])
            if v['checker']['attempt'] is not None:
                require(v['checker']['attempt']['operation_id']==self._id('check-driver'))
        if v.get('completion') is not None:
            from framework.lite.native_completion import validate
            validate(v['completion'])
            require(v['observation'] is not None and v['observation']['result'] is not None)
        elif v['format']=='console-native-execution/2':require(False)
        require(type(v['config']) is dict
            and set(v['config'])=={'worker_id','session_id','actor','launcher_binding','lease_seconds'})
        if v['observation'] is not None:
            from framework.lite.native_capture import validate_observation
            validate_observation(v['observation'])
            attempt=v['observation']['attempt']
            if attempt is not None:
                require(attempt['operation_id']==self._id('capture') and attempt['preservation_operation_id']==self._id('preserve')
                    and len(v['operations'])==3 and all(row['observed'] is True for row in v['operations'])
                    and attempt['launch_operations_sha256']==fingerprint(v['operations']))
        if v.get('checker') is not None and v['checker']['launch'] is not None:
            from framework.quality.expense_checker_launcher import canonical as launcher_canonical
            from framework.lite.native_capture import digest
            observation=v['observation'];launch=v['checker']['launch'];config=launch['config']
            require(observation is not None and observation['attempt'] is not None and observation['result'] is not None
                and config['operation_id']==observation['attempt']['operation_id']
                and config['capture_relative_path']==observation['result']['relative_path']
                and config['input_manifest_sha256']==observation['result']['input_manifest_sha256']
                and config['capture_request_sha256']==digest(launcher_canonical(observation['attempt']))
                and config['capture_result_sha256']==digest(launcher_canonical(observation['result']))
                and timestamp(launch['source_expires_at'])<=timestamp(self._flow_inputs()['authorization']['payload']['expires_at']))
        require(type(v['config']['lease_seconds']) is int and 1 <= v['config']['lease_seconds'] <= 3600
            and all(type(v['config'][key]) is str and v['config'][key] for key in ('worker_id','session_id','actor'))
            and type(v['config']['launcher_binding']) is str and HASH.fullmatch(v['config']['launcher_binding']))
        require(type(v['operations']) is list and len(v['operations'])<=3)
        order=('claim','prepare','launch')
        for i,row in enumerate(v['operations']):
            require(type(row) is dict and set(row)=={'step','request','observed','receipt_sha256'}
                and row['step']==order[i] and type(row['observed']) is bool
                and type(row['request']) is dict and row['request'].get('operation_id')==self._id(row['step'])
                and (row['receipt_sha256'] is None if not row['observed'] else bool(HASH.fullmatch(row['receipt_sha256'] or '')))
                and (i==len(v['operations'])-1 or row['observed']))

    def _id(self,step):return 'console:'+self._flow_inputs()['binding']['bootstrap_id']+':native:'+step

    def _save(self,value):
        self.inputs=copy.deepcopy(value)
        try:require(self._preserve(copy.deepcopy(value)) is True)
        except BaseException:self._blocked=True;raise

    def _handle(self,payload,confirm=False):
        require(type(payload) is dict and set(payload)==({'handle','confirm'} if confirm else {'handle'}))
        require(payload['handle']==self._flow_inputs()['handle'] and (not confirm or payload['confirm'] is True))

    def _base(self):
        flow=self._flow_inputs();status=self._flow_status({'handle':flow['handle']})
        require(flow['binding'].get('task_profile')==PROFILE and status['source']=='native_task'
            and status['registration']['status']=='committed' and status['authorization']['receipt_status']=='committed'
            and not status['reconciliation_required'] and not status['consistency_error_count'])
        observed=self.store.inspect();state=observed['state'];snapshot=state['snapshot'];project=snapshot['project']
        require(not observed['consistency_errors'] and state['store_id']==flow['binding']['store_id']
            and state['revision']==status['revision'] and not project['paused'] and project['budget']=='available')
        wp=find(snapshot['work_packages'],flow['registration']['payload']['work_package']['id'])
        grant=find(snapshot['authorizations'],wp['authorization_ref']);request=flow['authorization']['payload']
        expected=dict(id='auth-native-'+fingerprint(dict(request=request,issuer=flow['binding']['actor']))[:24],
            issuer=flow['binding']['actor'],decision_ref=request['decision_ref'],wp_refs=[wp['id']],role_refs=[wp['accountable_role']],
            environment_refs=request['environment_refs'],allowed_paths=PATHS,external_effects=[],state='granted',expires_at=request['expires_at'])
        require(grant==expected and timestamp(now())<timestamp(grant['expires_at']) and wp['kind']=='code'
            and wp['allowed_paths']==PATHS and not wp['blocking_conditions'])
        initial=flow['registration']['payload']['work_package']
        mutable={'state','revision','authorization_ref','assignment_ref','implementer','blocking_conditions'}
        require(all(wp.get(key)==value for key,value in initial.items() if key not in mutable))
        if self.inputs:
            require(self.inputs['handle']==flow['handle'] and self.inputs['wp_id']==wp['id']
                and self.inputs['registration_sha256']==fingerprint(flow['registration'])
                and self.inputs['authorization_sha256']==fingerprint(flow['authorization']))
        return flow,state,wp,grant

    def configure(self, *, worker_id, session_id, actor, launcher, lease_seconds=600):
        require(type(launcher) is UbuntuNativeLauncher and launcher.project_root==self.root
            and type(lease_seconds) is int and 1<=lease_seconds<=3600)
        if launcher.cgroup_deployment is not None:
            require(launcher.cgroup_deployment['operation_id']==self._id('launch'))
        if self.inputs is None:
            flow,state,wp,grant=self._base()
        else:
            self._shape();flow=self._flow_inputs();state=self.store.inspect()['state']
            wp=find(state['snapshot']['work_packages'],self.inputs['wp_id'])
            grant=find(state['snapshot']['authorizations'],wp['authorization_ref'])
        worker=find(state['snapshot']['workers'],worker_id);session=find(state['snapshot']['sessions'],session_id)
        require(worker['principal']==actor and worker['host_ref']==launcher.host_id and worker['host_ref'] in grant['environment_refs']
            and 'code' in worker['capabilities'] and wp['accountable_role'] in worker['role_refs']
            and session['worker_ref']==worker_id and session['host_ref']==worker['host_ref'] and session['provider_ref']==worker['provider_ref'])
        # A resource row or callback is not live admission. The original adapter
        # checks the registered tool/provider/quota/lifecycle again at launch.
        require('worker_runtime' in state)
        if self.inputs is None:lifecycle.claimable(state,worker_id,now())
        value=dict(format='console-native-execution/1',handle=flow['handle'],wp_id=wp['id'],
            registration_sha256=fingerprint(flow['registration']),authorization_sha256=fingerprint(flow['authorization']),
            config=dict(worker_id=worker_id,session_id=session_id,actor=actor,launcher_binding=launcher.binding,lease_seconds=lease_seconds),
            operations=[],observation=None)
        if self.inputs:
            require({k:v for k,v in self.inputs.items() if k not in ('format','operations','observation','completion','checker')}=={k:v for k,v in value.items() if k not in ('format','operations','observation','completion','checker')})
        else:
            require(wp['assignment_ref'] is None and wp['id'] not in state['deliveries']
                and not any(self._id(step) in state['operations'] for step in ('claim','prepare','launch')))
            self._save(value)
        self.launcher=launcher
        return self.status({'handle':flow['handle']})

    def _authority(self,state):
        row=self.inputs['operations'][0];request=row['request'];receipt=state['operations'][request['operation_id']]
        require(receipt['action']=='claim' and receipt['actor']==self.inputs['config']['actor']
            and receipt['intent']==fingerprint(dict(action='claim',payload=request['payload'],actor=receipt['actor']))
            and receipt['revision']==request['expected_revision']+1 and receipt['status']=='committed')
        require(row['observed'] is False or fingerprint(receipt)==row['receipt_sha256'])
        require(request['payload']==dict(wp_id=self.inputs['wp_id'],worker_id=self.inputs['config']['worker_id'],
            session_id=self.inputs['config']['session_id'],lease_seconds=self.inputs['config']['lease_seconds']))
        result=receipt['result'];assignment=find(state['snapshot']['assignments'],result['assignment_id'])
        return dict(assignment_id=result['assignment_id'],workspace_id=assignment['workspace_id'],epoch=result['epoch'],token=result['token'])

    def _executor(self,state):
        require(self.launcher is not None and self.launcher.binding==self.inputs['config']['launcher_binding'])
        if self.executor is None:self.executor=self.launcher.bind(authority=self._authority(state),actor=self.inputs['config']['actor'])
        require(type(self.executor) is ProcessExecutor and isinstance(self.executor.reservations,StoreBinding))
        return self.executor

    def _attempt(self,step,request):
        value=copy.deepcopy(self.inputs);value['operations'].append(dict(step=step,request=request,observed=False,receipt_sha256=None));self._save(value)

    def _observed(self,receipt):
        value=copy.deepcopy(self.inputs);value['operations'][-1].update(observed=True,receipt_sha256=fingerprint(receipt));self._save(value)

    def execute(self,payload):
        self._handle(payload,True);require(self.inputs is not None and self.launcher is not None and not self._blocked)
        require(not self.inputs['operations'])  # Never replay launch after response loss or restart.
        try:
            flow,state,wp,grant=self._base();config=self.inputs['config']
            claim=dict(operation_id=self._id('claim'),payload=dict(wp_id=wp['id'],worker_id=config['worker_id'],session_id=config['session_id'],lease_seconds=config['lease_seconds']),expected_revision=state['revision'])
            self._attempt('claim',claim);self.store.change('claim',claim['payload'],config['actor'],claim['expected_revision'],claim['operation_id'])
            state=self.store.inspect()['state'];authority=self._authority(state);self._observed(state['operations'][claim['operation_id']])
            creds={k:authority[k] for k in ('assignment_id','epoch','token')}
            request=dict(operation_id=self._id('prepare'),payload=creds,expected_revision=state['revision'])
            self._attempt('prepare',request);prepare(self.root,creds,config['actor'],request['expected_revision'],request['operation_id'])
            state=self.store.inspect()['state'];receipt=state['operations'][request['operation_id']]
            require(receipt['action']=='start' and receipt['revision']==request['expected_revision']+1
                and receipt['intent']==fingerprint(dict(action='start',payload=creds,actor=config['actor'])))
            require(state['workspaces'][authority['workspace_id']]['state']=='prepared');self._observed(receipt)
            self._base();executor=self._executor(state)
            proposal=bounded_run_request(work_package_id=wp['id'],assignment_id=authority['assignment_id'],baseline_sha=wp['baseline_sha'],
                prompt=PROMPT,timeout_seconds=240,max_output_bytes=1048576,model=executor.selection.get('model'))
            proposal.update(selection=copy.deepcopy(executor.selection),execution_authorized=False)
            request=dict(operation_id=self._id('launch'),authority=authority,proposal=proposal)
            self._attempt('launch',request)
            record=executor.start(**request)
            require(record['authority']==authority and record['binding_sha256']==executor.binding and record['stdin_sha256']==digest(PROMPT.encode())
                and record['state'] in ('running','exited'))
            self._observed(dict(invocation_id=record['invocation_id'],binding_sha256=record['binding_sha256'],intent_sha256=record['intent_sha256']))
        except BaseException:self._blocked=True;raise
        return self.status({'handle':payload['handle']})

    def _record(self,state):
        executor=self._executor(state)
        identity='inv-'+fingerprint(dict(operation_id=self._id('launch'),binding=executor.binding))
        record=executor.status(invocation_id=identity)
        authority=self._authority(state)
        prepared=self.inputs['operations'][1];request=prepared['request']
        creds={k:authority[k] for k in ('assignment_id','epoch','token')}
        receipt=state['operations'][request['operation_id']]
        require(request['payload']==creds and receipt['action']=='start'
            and receipt['revision']==request['expected_revision']+1
            and receipt['intent']==fingerprint(dict(action='start',payload=creds,actor=self.inputs['config']['actor']))
            and fingerprint(receipt)==prepared['receipt_sha256'])
        original=self.inputs['operations'][2]
        wp=find(state['snapshot']['work_packages'],self.inputs['wp_id'])
        expected=bounded_run_request(work_package_id=wp['id'],assignment_id=authority['assignment_id'],
            baseline_sha=wp['baseline_sha'],prompt=PROMPT,timeout_seconds=240,max_output_bytes=1048576,model=executor.selection.get('model'))
        expected.update(selection=copy.deepcopy(executor.selection),execution_authorized=False)
        require(original['request']==dict(operation_id=self._id('launch'),authority=authority,proposal=expected))
        require(record['authority']==authority and record['work_package_id']==self.inputs['wp_id']
            and record['stdin_sha256']==digest(PROMPT.encode())
            and original['receipt_sha256']==fingerprint(dict(invocation_id=record['invocation_id'],
                binding_sha256=record['binding_sha256'],intent_sha256=record['intent_sha256'])))
        return executor,record

    def collect(self,payload):
        self._handle(payload,True)
        if getattr(self,'completion',None) is None:
            require(self.check_driver is not None)
            self.check_driver.request()
            return self.status({'handle':payload['handle']})
        self._shape()
        # Completion owns read-only adoption of original committed facts. A
        # partial capture or unreturned effect cannot be reset by this route.
        self.completion.collect()
        return self.status({'handle':payload['handle']})

    def configure_check_driver(self, **dependencies):
        from framework.lite.native_check_driver import NativeCheckDriver
        self._shape()
        self.check_driver=NativeCheckDriver(self,**dependencies)
        return self.status({'handle':self.inputs['handle']})

    def tick_checker(self):
        if self.check_driver is not None:self.check_driver.tick()

    def close_checker(self):
        if self.check_driver is not None:self.check_driver.close()

    def configure_completion(self, **dependencies):
        from framework.lite.native_completion import NativeCompletion
        self._shape()
        self.completion=NativeCompletion(self,**dependencies)
        return self.status({'handle':self.inputs['handle']})

    def configure_completion_observer(self, *, observer, reader, expected_result_sha256,
                                      recovery_review_sha256, worker_id, session_id, actor, lease_seconds=600):
        """Trusted composition using this controller's ALREADY bound executor.

        No executor getter, new bind, invocation or observer call. A restored
        controller must first recover its original executor through existing
        status/capture reads. The supplied observer still needs independent
        admission; its callable type and review pin establish no stop proof.
        """
        from framework.adapters.reconciliation import RecoveryController
        from framework.lite.native_check_result import NativeCheckResultReader
        require(not self._blocked and self.inputs is not None and self.executor is not None
                and callable(observer) and type(reader) is NativeCheckResultReader
                and self.capture_bridge is reader.bridge and reader.bridge.root==self.root)
        self._shape()
        original=self.inputs['observation'];flow=self._flow_inputs()
        require(original is not None and original['attempt'] is not None and original['result'] is not None
                and original['attempt']['flow_sha256']==fingerprint(flow)
                and all(row['observed'] for row in (self.inputs.get('completion') or {}).get('steps',[])))
        observed=self.store.inspect();state=observed['state'];project=state['snapshot']['project']
        require(not observed['consistency_errors'] and state['store_id']==flow['binding']['store_id']
                and not project['paused'] and project['budget']=='available')
        wp=find(state['snapshot']['work_packages'],self.inputs['wp_id'])
        grant=find(state['snapshot']['authorizations'],wp['authorization_ref'])
        require(grant['state']=='granted' and timestamp(now())<timestamp(grant['expires_at']))
        executor,record=self._record(state)  # Cached instance only: checked above.
        request=original['attempt']
        require(executor is self.executor and record['state']=='exited'
                and type(record['exit_code']) is int and record['exit_code']==0
                and record['invocation_id']==request['invocation_id']
                and record['binding_sha256']==request['binding_sha256']
                and record['intent_sha256']==request['invocation_intent_sha256']
                and record['stdout_sha256']==request['stdout_sha256']
                and record['stderr_sha256']==request['stderr_sha256'])
        self.capture_bridge.replay(request=request,result=original['result'])
        latest=self.store.inspect()
        require(not latest['consistency_errors'] and latest['state']==state)
        return self.configure_completion(reader=reader,
            recovery=RecoveryController(executor,observer=observer),expected_result_sha256=expected_result_sha256,
            recovery_review_sha256=recovery_review_sha256,worker_id=worker_id,session_id=session_id,
            actor=actor,lease_seconds=lease_seconds)

    def configure_capture(self, bridge):
        """Trusted dependency ingress only; no HTTP route or inferred admission."""
        from framework.lite.native_capture import NativeCaptureBridge
        require(type(bridge) is NativeCaptureBridge and bridge.root==self.root and self.inputs is not None)
        self._shape()
        observation=self.inputs['observation']
        if observation is None:
            require(not self._blocked)
            value=copy.deepcopy(self.inputs)
            value['observation']=dict(format='native-checker-capture/1',spec=copy.deepcopy(bridge.spec),attempt=None,result=None)
            self._save(value)
        else:require(fingerprint(observation['spec'])==bridge.binding)
        self.capture_bridge=bridge

    def capture_inputs(self,payload):
        """Trusted explicit capture, never checker execution, resume or submit.

        The original bootstrap journals the attempt BEFORE preservation can
        observe a terminal result or revoke/checkpoint an assignment. A crash
        never adopts a partial export or calls preservation again. Historical
        completed replay does not require or renew today's execution grant.
        """
        self._handle(payload,True)
        require(self.inputs is not None and self.capture_bridge is not None and not self._blocked)
        self._shape();observation=self.inputs['observation'];flow=self._flow_inputs()
        require(observation is not None and fingerprint(observation['spec'])==self.capture_bridge.binding
            and self.inputs['handle']==flow['handle']
            and self.inputs['registration_sha256']==fingerprint(flow['registration'])
            and self.inputs['authorization_sha256']==fingerprint(flow['authorization']))
        if observation['attempt'] is not None:
            require(observation['result'] is not None and observation['attempt']['flow_sha256']==fingerprint(flow))
            return self.capture_bridge.replay(request=observation['attempt'],result=observation['result'])
        require(not self._blocked and len(self.inputs['operations'])==3
            and all(row['observed'] is True for row in self.inputs['operations']))
        status=self._flow_status({'handle':flow['handle']})
        require(status['registration']['status']=='committed' and status['authorization']['receipt_status']=='committed')
        executor,record=self._record(self.store.inspect()['state'])
        request=self.capture_bridge.preview(executor,record,operation_id=self._id('capture'),
            preservation_operation_id=self._id('preserve'),flow=flow,operations=self.inputs['operations'])
        value=copy.deepcopy(self.inputs);value['observation']['attempt']=request;self._save(value)
        try:
            result=self.capture_bridge.materialize(executor,record,request=request,flow=flow,operations=self.inputs['operations'])
            value=copy.deepcopy(self.inputs);value['observation']['result']=result;self._save(value)
            self._shape()
            return copy.deepcopy(result)
        except BaseException:self._blocked=True;raise

    def status(self,payload):
        self._handle(payload);flow=self._flow_inputs();draft=flow.get('registration');wp_id=draft['payload']['work_package']['id'] if draft else None
        out=dict(format='lite-console-native/1',source='native_task',task_profile=PROFILE,project_id=flow['binding']['project_id'],
            handle=flow['handle'],wp_id=wp_id,operation_id=self._id('launch') if self.inputs else None,
            configured=self.inputs is not None,stage='not_configured',can_execute=False,can_collect=False,
            reconciliation_required=self._blocked,invocation_available=self.launcher is not None,execution_admission='not_asserted',
            process=dict(state='not_started',exit_code=None),delivery=dict(artifact=ARTIFACT,observed=False,submitted=False,sha256=None),
            checks=dict(status='missing',passed=0,total=0),engineering_accepted=False)
        if self.inputs is None:return out
        try:
            self._shape();state=self.store.inspect()['state'];rows=self.inputs['operations']
            unknown=(self._blocked or any(not r['observed'] for r in rows)
                or bool(rows and len(rows)<3) or bool(len(rows)==3 and self.launcher is None))
            # Capture preserves an unresolved invocation, not a writer fence.
            # Both partial and complete exports remain blocked for execution.
            unknown=unknown or bool(self.inputs['observation'] and self.inputs['observation']['attempt'] is not None)
            if len(rows)==3 and self.launcher is None:
                out['process']=dict(state='unknown',exit_code=None)
            out.update(stage='ready',reconciliation_required=unknown)
            try:self._base();valid=True
            except (ValueError,KeyError):valid=False
            out['can_execute']=not rows and valid and not unknown and self.launcher is not None
            if len(rows)>=3 and rows[2]['observed'] and self.launcher is not None:
                executor,record=self._record(state)
                running=record['state']=='running';exited=record['state']=='exited';bad=record['state']=='outcome_unknown'
                out['process']=dict(state='running' if running else 'exited' if exited else 'unknown' if bad else 'failed',exit_code=record['exit_code'])
                out['stage']='running' if running else 'result_available' if exited else 'blocked'
                unknown=unknown or bad
                out['can_collect']=False  # Concrete trusted completion dependencies are separate.
                if exited and record['exit_code']!=0:out['stage']='failed'
            if unknown:out.update(stage='blocked',reconciliation_required=True,can_execute=False,can_collect=False)
            elif not valid:out.update(can_execute=False,can_collect=False)
            if self.check_driver is not None and self.inputs.get('completion') is None:
                check_stage=self.check_driver.status()
                if check_stage is not None:
                    out.update(stage=check_stage,reconciliation_required=True,can_execute=False,
                        can_collect=check_stage=='check_ready')
            elif self.inputs.get('checker') is not None and self.inputs.get('completion') is None:
                out.update(stage='blocked',reconciliation_required=True,can_execute=False,can_collect=False)
            if self.inputs.get('completion') is not None and self.completion is not None:
                completion=self.completion.status();checked=completion['checks']
                # A provisional capture alone never clears unknown. Only the
                # independently observed, original committed reconciliation does.
                resolved=completion['recovered'] and not completion['reconciliation_required']
                out.update(can_execute=False,can_collect=completion['can_collect'],
                    reconciliation_required=not resolved or completion['reconciliation_required'])
                if checked is not None:
                    out['checks']=dict(status=checked['status'],passed=checked['passed'],total=checked['total'])
                    out['delivery'].update(observed=True,sha256=checked['artifact_sha256'])
                    if checked['status']=='failed':out.update(stage='failed',can_collect=False)
                    elif resolved:out['stage']='observed'
                    elif (completion['can_collect'] and not completion['reconciliation_required']
                          and out['process']==dict(state='exited',exit_code=0)):
                        # Permission to request original reconciliation, not a
                        # claim that the source domain is already reconciled.
                        out['stage']='completion_ready'
                    else:out['can_collect']=False
                if completion['submitted']:
                    out['delivery']['submitted']=True
                    out.update(stage='submitted',reconciliation_required=False,can_collect=False)
        except (ValueError,KeyError,OSError,TypeError):out.update(stage='blocked',reconciliation_required=True,can_execute=False,can_collect=False)
        return out
