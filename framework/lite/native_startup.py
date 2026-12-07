"""Trusted first-install resource composition, not another authority store.

The original Owner requests and resource observation are supplied by the trusted
deployment, never HTTP. Pins preserve those inputs; neither pins nor this module
authenticate a caller or prove quota/login/admission. No defaults create an
available resource, task grant, provider process, model session or acceptance.

Only the fixed installed native project is addressed. Original requests/attempts
live in a sibling provenance directory under the installation lifecycle lock.
Store remains authoritative. A lost reply can adopt only the exact committed
receipt; an attempted operation without that receipt is never sent again.
"""
import copy
import json
import os
import re

from framework.core.protocol import timestamp
from framework.lite import native_install as installation
from framework.local.storage import canonical, fingerprint
from framework.local.store import Store, now
from framework.local.lifecycle import resource

ACTIONS=('register-initial-budget','register-worker','enable-lifecycle')
LIMIT=65536


def require(value):
    if not value:raise ValueError('original native startup requires reconciliation')


def parsed(raw,pin):
    require(type(raw) is bytes and 0<len(raw)<=LIMIT and type(pin) is str
            and installation.HASH.fullmatch(pin) and installation._sha(raw)==pin)
    value=json.loads(raw)
    require(type(value) is dict and canonical(value)==raw)
    return value


def inputs(raw,pin,observation_raw,observation_pin,setup,setup_pin,installed):
    value=parsed(raw,pin);observation=parsed(observation_raw,observation_pin)
    require(set(value)=={'format','setup_sha256','installation_sha256','store_id','project_id',
                        'actor','resource_observation_sha256','requests'}
            and value['format']=='native-startup-requests/1'
            and value['setup_sha256']==setup_pin
            and value['installation_sha256']==fingerprint(installed)
            and value['store_id']==installed['store_id'] and value['project_id']==installation.PROJECT_ID
            and value['actor']==setup['actor'] and value['resource_observation_sha256']==observation_pin)
    rows=value['requests']
    require(type(rows) is list and len(rows)==3)
    for index,row in enumerate(rows):
        require(type(row) is dict and set(row)=={'action','operation_id','expected_revision','payload'}
                and row['action']==ACTIONS[index] and type(row['operation_id']) is str
                and re.fullmatch(r'[A-Za-z0-9._:-]{1,128}',row['operation_id'])
                and type(row['expected_revision']) is int and row['expected_revision']>=0
                and type(row['payload']) is dict)
    require(len({row['operation_id'] for row in rows})==3
            and [row['expected_revision'] for row in rows]==list(range(rows[0]['expected_revision'],rows[0]['expected_revision']+3)))
    budget,registration,lifecycle=[row['payload'] for row in rows]
    require(set(budget)=={'store_id','project_id','budget','decision_ref'}
            and budget['store_id']==value['store_id'] and budget['project_id']==value['project_id']
            and budget['budget']=='available' and type(budget['decision_ref']) is str
            and bool(budget['decision_ref'].strip()) and len(budget['decision_ref'])<=2048 and '\0' not in budget['decision_ref'])
    require(set(registration)=={'provider','host','worker','session'}
            and all(type(v) is dict for v in registration.values()))
    worker=registration['worker'];session=registration['session'];provider=registration['provider'];host=registration['host']
    require(worker['provider_ref']==provider['id'] and worker['host_ref']==host['id']
            and session['worker_ref']==worker['id'] and session['provider_ref']==provider['id']
            and session['host_ref']==host['id'] and provider['adapter']=='codex'
            and 'code' in worker['capabilities'] and 'role-owner' in worker['role_refs'])
    require(set(lifecycle)=={'workers','policy'} and type(lifecycle['workers']) is list
            and len(lifecycle['workers'])==1 and type(lifecycle['policy']) is dict)
    member=lifecycle['workers'][0]
    require(type(member) is dict and set(member)=={'worker_id','quota_group','auth_identity','mode',
            'resource','authenticated','authorized'} and member['worker_id']==worker['id']
            and type(member['authenticated']) is bool and type(member['authorized']) is bool
            and member['mode'] in ('dedicated','elastic','restricted')
            and all(type(member[k]) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}',member[k])
                    for k in ('quota_group','auth_identity')))
    require(type(member['resource']) is dict and set(member['resource'])=={
            'agent_tool','model_provider','model','credential_ref'}
            and resource(member)==member['resource'] and member['resource']['agent_tool']=='codex'
            and member['resource']['model_provider'] is not None)
    require(set(observation)=={'format','store_id','registration_sha256','lifecycle_sha256',
                              'observed_at','expires_at','evidence_refs'}
            and observation['format']=='native-startup-resource-observation/1'
            and observation['store_id']==value['store_id']
            and observation['registration_sha256']==fingerprint(registration)
            and observation['lifecycle_sha256']==fingerprint(lifecycle)
            and type(observation['observed_at']) is str and type(observation['expires_at']) is str
            and timestamp(observation['observed_at'])<timestamp(observation['expires_at']))
    refs=observation['evidence_refs']
    require(type(refs) is list and 0<len(refs)<=16
            and all(type(r) is str and 0<len(r)<=1024 and '\0' not in r for r in refs)
            and len(set(refs))==len(refs))
    return value,observation


def fresh(observation):
    require(timestamp(observation['observed_at'])<=timestamp(now())<timestamp(observation['expires_at']))


def receipt(state,row,actor):
    saved=state['operations'].get(row['operation_id'])
    require(type(saved) is dict and saved['status']=='committed' and saved['action']==row['action']
            and saved['actor']==actor and type(saved['revision']) is int
            and saved['revision']==row['expected_revision']+1
            and saved['intent']==fingerprint(dict(action=row['action'],payload=row['payload'],actor=actor)))
    return copy.deepcopy(saved)


def _result(value,pin,observation_pin,receipts):
    registration=value['requests'][1]['payload'];member=value['requests'][2]['payload']['workers'][0]
    worker=registration['worker']
    return dict(format='native-startup-result/1',store_id=value['store_id'],project_id=value['project_id'],
        requests_sha256=pin,resource_observation_sha256=observation_pin,
        operation_receipts={row['operation_id']:fingerprint(saved) for row,saved in zip(value['requests'],receipts)},
        worker=dict(worker_id=worker['id'],session_id=registration['session']['id'],actor=worker['principal']),
        selection=dict(adapter_id=registration['provider']['adapter'],quota_group=member['quota_group'],**member['resource']),
        current_readiness='not_observed',execution_authorized=False,worker_started=False,
        task_grants_created=0,engineering_accepted=False)


def _run(*,original_setup_bytes,setup_sha256,original_requests_bytes,requests_sha256,
         resource_observation_bytes,resource_observation_sha256,apply):
    setup=installation._setup(original_setup_bytes,setup_sha256)
    with installation._locked() as (folder,guard):
        _,plan,initial=installation._prepared(folder,original_setup_bytes,setup_sha256)
        require(os.path.lexists(folder/'installed.json'))
        installed=installation._committed(folder,setup,plan,setup_sha256)
        value,observation=inputs(original_requests_bytes,requests_sha256,resource_observation_bytes,
            resource_observation_sha256,setup,setup_sha256,installed)
        root=installation.BASE/'resource-startup';store=Store(installation.BASE/'project')
        existed=os.path.lexists(root)
        if not existed:
            require(apply);fresh(observation)
            inspected=store.inspect()
            require(not inspected['consistency_errors'] and inspected['state']==initial
                    and value['requests'][0]['expected_revision']==initial['revision'])
            root.mkdir(mode=0o700);installation._sync(installation.BASE)
            installation._save(root/'requests.json',original_requests_bytes)
            installation._save(root/'resource-observation.json',resource_observation_bytes)
        identity=installation._directory(root)
        require(installation._read(root/'requests.json')==original_requests_bytes
                and installation._read(root/'resource-observation.json')==resource_observation_bytes)
        allowed={'requests.json','resource-observation.json','completed.json'}|{
            '%02d.%s.json'%(i,suffix) for i in range(3) for suffix in ('intent','result')}
        require(set(os.listdir(root))<=allowed)
        if os.path.lexists(root/'completed.json'):require(set(os.listdir(root))==allowed)
        def check():
            guard();require(installation._directory(root)==identity
                and installation._read(root/'requests.json')==original_requests_bytes
                and installation._read(root/'resource-observation.json')==resource_observation_bytes)
        complete=[]
        for index,row in enumerate(value['requests']):
            check();state=store.inspect()['state'];require(state['store_id']==value['store_id'])
            attempt=root/('%02d.intent.json'%index);result=root/('%02d.result.json'%index)
            intent=dict(format='native-startup-intent/1',requests_sha256=requests_sha256,
                store_id=value['store_id'],actor=value['actor'],request=row)
            if os.path.lexists(attempt):
                require(installation._json(attempt)==intent)
                saved=receipt(state,row,value['actor'])  # Missing receipt is UNKNOWN, not permission to retry.
            else:
                require(apply and not os.path.lexists(result) and not os.path.lexists(root/'completed.json')
                        and row['operation_id'] not in state['operations'])
                fresh(observation)
                require(state['revision']==row['expected_revision'])
                installation._save(attempt,canonical(intent));check();fresh(observation)
                returned=store.change(row['action'],copy.deepcopy(row['payload']),value['actor'],
                    row['expected_revision'],row['operation_id'])
                check();saved=receipt(store.inspect()['state'],row,value['actor'])
                require(returned['operation']==saved)
            if os.path.lexists(result):require(installation._json(result)==saved)
            else:
                require(apply)
                installation._save(result,canonical(saved))
            complete.append(saved)
        check();result=_result(value,requests_sha256,resource_observation_sha256,complete)
        if os.path.lexists(root/'completed.json'):require(installation._json(root/'completed.json')==result)
        else:
            require(apply);installation._save(root/'completed.json',canonical(result))
        check()
        return copy.deepcopy(result)


def apply_native_startup(*,original_setup_bytes,setup_sha256,original_requests_bytes,requests_sha256,
                         resource_observation_bytes,resource_observation_sha256):
    """Explicit original three Store requests; no changed-ID or unknown retry."""
    return _run(original_setup_bytes=original_setup_bytes,setup_sha256=setup_sha256,
        original_requests_bytes=original_requests_bytes,requests_sha256=requests_sha256,
        resource_observation_bytes=resource_observation_bytes,
        resource_observation_sha256=resource_observation_sha256,apply=True)


def read_native_startup(*,original_setup_bytes,setup_sha256,original_requests_bytes,requests_sha256,
                        resource_observation_bytes,resource_observation_sha256):
    """Read original completed binding, even after expiry; never refresh state.

    Returned metadata feeds existing open_native_user_service_console. Actual
    lifecycle heartbeat/auth/quota, finite task authorization and launch admission
    remain separate current checks. Missing completion is not repaired here.
    """
    return _run(original_setup_bytes=original_setup_bytes,setup_sha256=setup_sha256,
        original_requests_bytes=original_requests_bytes,requests_sha256=requests_sha256,
        resource_observation_bytes=resource_observation_bytes,
        resource_observation_sha256=resource_observation_sha256,apply=False)
