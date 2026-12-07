"""Pure fixed-document Linux receipt contract; no execution or admission.

The operator's independent trust/plan pins and an externally protected recorder
root are prerequisites. Matching JSON or Docker-shaped records cannot establish
that protection or prove a recorder was actually used. This module only binds
and rechecks original bytes; it never creates execution or stop observations.
"""
from datetime import datetime
from pathlib import Path
import re

from framework.quality import collector as base

PLAN = 'linux-document-quality-plan/1'
EVIDENCE = 'linux-document-quality-evidence/1'
PROFILE = 'linux-fixed-document-checker/1'
SANDBOX = 'linux-fixed-document-container/1'
# Exact checker introduced by linux_quality_capsule; changing it is a new profile review.
CHECKER_SHA256 = 'c9dd429f7089fed87917bf8a82c60a552b05db2029b2711e398676fa9231bfe0'
PIN_KEYS = 'binding_sha256 capsule_sha256 oracle_sha256 collector_sha256 domain_sha256 controller_sha256 recorder_sha256 review_sha256'
DOMAIN_KEYS = ('format profile image_sha256 python_sha256 python_version controller_sha256 '
               'recorder_sha256 review_sha256 contract_sha256 container_subject_root container_plan container_scratch_root')
PLAN_KEYS = ('format run_id wp_id wp_revision kind trusted_root scratch_root subject_root entrypoint '
             'subject commit_object manifest collector_sha256 environment tests linux_document')


def require(condition):
    if not condition:
        raise ValueError('unverifiable Linux document record')


def hash_value(value):
    require(type(value) is str and base.HASH.fullmatch(value) is not None)
    return value


def timestamp(value):
    require(type(value) is str and len(value) <= 80)
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(result.tzinfo is not None and result.utcoffset() is not None)
    return result


class Reads:
    """Bounded fixed reads, followed by a byte recheck; never a write-protection proof."""
    def __init__(self):
        self.original = {}

    def read(self, path, limit=4 * 1024 * 1024):
        path = Path(path)
        raw, _ = base.regular(path, limit)
        if path in self.original:
            require(self.original[path] == (raw, limit))
        self.original[path] = (raw, limit)
        return raw

    def json(self, path, limit=4 * 1024 * 1024):
        return base.strict_json(self.read(path, limit))

    def unchanged(self):
        for path, (raw, limit) in self.original.items():
            require(base.regular(path, limit)[0] == raw)


def pinned_inputs(plan, reads):
    root = Path(plan['trusted_root']); binding = plan['linux_document']
    loaded = {}
    for name, pin_key in [('domain.json', 'domain_sha256'), ('capsule.json', 'capsule_sha256'),
                          ('oracle.json', 'oracle_sha256'), ('review.json', 'review_sha256'),
                          ('controller.py', 'controller_sha256'), ('recorder.py', 'recorder_sha256'),
                          ('subject/delivery-binding.json', 'binding_sha256')]:
        raw = reads.read(root / name, 1024 * 1024)
        require(base.digest(raw) == binding[pin_key])
        loaded[name] = raw
    raw = reads.read(root / 'collector.py', 1024 * 1024)
    require(base.digest(raw) == plan['collector_sha256'])
    domain = base.strict_json(loaded['domain.json']); base.fields(domain, DOMAIN_KEYS)
    require(domain['format'] == 'linux-document-domain/1' and domain['profile'] == PROFILE)
    for key in ('image_sha256', 'python_sha256', 'controller_sha256', 'recorder_sha256', 'review_sha256', 'contract_sha256'):
        hash_value(domain[key])
    require(all(domain[key] == binding[key] for key in ('controller_sha256', 'recorder_sha256', 'review_sha256')))
    require(domain['container_subject_root'] == '/T/subject' and domain['container_plan'] == '/T/plan.json'
            and domain['container_scratch_root'] == '/C' and domain['python_version'] == plan['environment']['python_version'])
    helper = reads.read(root / 'linux_contract.py', 1024 * 1024)
    require(base.digest(helper) == domain['contract_sha256'])
    require(base.regular(Path(__file__).resolve(), 1024 * 1024)[0] == helper)
    capsule = base.strict_json(loaded['capsule.json']); base.fields(capsule, 'format profile capsule')
    require(capsule['format'] == 'linux-document-capsule/1' and capsule['profile'] == PROFILE)
    base.fields(capsule['capsule'], 'subject manifest commit_object entrypoint')
    require(all(capsule['capsule'][key] == plan[key] for key in ('subject', 'manifest', 'commit_object', 'entrypoint')))
    oracle = base.strict_json(loaded['oracle.json']); base.fields(oracle, 'format wp_id wp_revision criteria_ref tests')
    require(oracle['format'] == 'document-acceptance-oracle/1'
            and type(oracle['criteria_ref']) is str and 0 < len(oracle['criteria_ref'].strip()) <= 2048
            and all(oracle[key] == plan[key] for key in ('wp_id', 'wp_revision', 'tests')))
    for name, value in [('domain.json', domain), ('capsule.json', capsule), ('oracle.json', oracle)]:
        require(loaded[name] == base.canonical(value))
    delivery = base.strict_json(loaded['subject/delivery-binding.json'])
    base.fields(delivery, 'format wp_id wp_revision assignment_id worker_id workspace_id epoch token path '
                'artifact_sha256 baseline_sha authority_sha256 submit_operation_id submit_revision provenance scope')
    require(delivery['format'] == 'worker-delivery-binding/1' and delivery['scope'] == 'document-artifact'
            and delivery['provenance'] == 'synthetic_fixture'
            and all(delivery[k] == plan[k] for k in ('wp_id', 'wp_revision')))
    for key in ('wp_revision', 'epoch', 'token', 'submit_revision'):
        base.integer(delivery[key], 1, 2**31)
    for key in ('assignment_id', 'worker_id', 'workspace_id', 'submit_operation_id'):
        require(type(delivery[key]) is str and base.ID.fullmatch(delivery[key]) is not None)
    base.relative(delivery['path']); hash_value(delivery['authority_sha256'])
    require(type(delivery['baseline_sha']) is str and base.GIT.fullmatch(delivery['baseline_sha']) is not None)
    require(base.digest(reads.read(root / 'subject/artifact.txt', 65536)) == delivery['artifact_sha256'])
    require(base.digest(reads.read(root / 'subject/check.py', 65536)) == CHECKER_SHA256)
    return domain


def validate_plan(plan, reads=None):
    reads = Reads() if reads is None else reads
    base.fields(plan, PLAN_KEYS)
    require(plan['format'] == PLAN and plan['kind'] == 'document' and plan['entrypoint'] == 'check.py')
    require(all(type(plan[k]) is str and base.ID.fullmatch(plan[k]) is not None for k in ('run_id', 'wp_id')))
    base.integer(plan['wp_revision'], 1, 2**31); hash_value(plan['collector_sha256'])
    root, scratch, source = (base.directory(plan[k]) for k in ('trusted_root', 'scratch_root', 'subject_root'))
    require(root != scratch and root not in scratch.parents and scratch not in root.parents and source == root / 'subject')
    require(type(plan['manifest']) is dict and set(plan['manifest']) == {'artifact.txt', 'check.py', 'delivery-binding.json'})
    base.fields(plan['environment'], 'platform python python_version sandbox')
    require(plan['environment']['platform'] == 'linux' and plan['environment']['python'] == '/usr/bin/python3'
            and plan['environment']['sandbox'] == SANDBOX
            and type(plan['environment']['python_version']) is str and 0 < len(plan['environment']['python_version']) <= 100)
    binding = plan['linux_document']; base.fields(binding, 'profile record_root ' + PIN_KEYS.replace('collector_sha256 ', ''))
    require(binding['profile'] == PROFILE and binding['record_root'] == str(root / 'records'))
    for key in PIN_KEYS.split():
        if key != 'collector_sha256': hash_value(binding[key])
    require(type(plan['tests']) is list and 1 <= len(plan['tests']) <= 32)
    ids = set(); budget = 0
    for case in plan['tests']:
        base.fields(case, 'id required input expected_exit expected_stdout_sha256 timeout_seconds skip_reason')
        require(type(case['id']) is str and base.ID.fullmatch(case['id']) is not None and case['id'] not in ids)
        ids.add(case['id']); base.integer(case['timeout_seconds'], 1, 30); budget += case['timeout_seconds']
        require(case['required'] is True and case['skip_reason'] is None and type(case['expected_exit']) is int
                and case['expected_exit'] == 0 and type(case['input']) is str and len(case['input'].encode()) <= 65536)
        hash_value(case['expected_stdout_sha256'])
    require(budget <= 120)
    base.verify_source(plan)
    domain = pinned_inputs(plan, reads)
    reads.unchanged()
    return domain


def container_name(plan_sha, case_id):
    return 'v4-quality-' + base.digest((plan_sha + ':' + case_id).encode())[:32]


def command():
    return ['/usr/bin/python3', '-I', '-B', '-S', '/T/subject/check.py']


def environment(case_id):
    return dict(PATH='/usr/bin:/bin', HOME='/C/' + case_id, TMPDIR='/C/' + case_id,
                LANG='C.UTF-8', LC_ALL='C.UTF-8', HOSTNAME='v4-quality-case',
                PLAYWRIGHT_BROWSERS_PATH='/ms-playwright', PYTHONUNBUFFERED='1',
                PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')


def boundary(value, plan, plan_sha, domain, case, terminal, running):
    require(type(value) is dict)
    config = value['Config']; host = value['HostConfig']; state = value['State']
    require(value['Id'] == terminal['cid'] and value['Name'] == '/' + container_name(plan_sha, case['id'])
            and value['Image'] == 'sha256:' + domain['image_sha256'] and value['Mounts'] == [])
    labels = config['Labels']
    require(all(labels[k] == v for k, v in {'v4.run': plan['run_id'], 'v4.case': case['id'],
        'v4.plan': plan_sha, 'v4.recorder': domain['recorder_sha256']}.items()))
    require(config['User'] == '65534:65534' and config['Hostname'] == 'v4-quality-case'
            and config['Entrypoint'] == command()[:1] and config['Cmd'] == command()[1:]
            and config['WorkingDir'] == '/C/' + case['id'] and config['OpenStdin'] is True
            and config['Tty'] is False and not config.get('Volumes')
            and sorted(config['Env']) == sorted(k + '=' + v for k, v in environment(case['id']).items()))
    require(host['NetworkMode'] == 'none' and host['ReadonlyRootfs'] is True and host['Privileged'] is False
            and host['PidMode'] == '' and host['IpcMode'] == 'private' and not host['CapAdd']
            and host['CapDrop'] == ['ALL'] and host['SecurityOpt'] == ['no-new-privileges:true']
            and host['PidsLimit'] == 32 and host['Memory'] == 268435456 and host['MemorySwap'] == 268435456
            and host['NanoCpus'] == 1000000000 and host['ShmSize'] == 16777216
            and all(not host[k] for k in ('PortBindings', 'Binds', 'VolumesFrom', 'Devices', 'DeviceRequests'))
            and host['Tmpfs'] == {'/C/' + case['id']: 'rw,noexec,nosuid,nodev,size=16m,mode=700,uid=65534,gid=65534'}
            and host['LogConfig'] == {'Type': 'none', 'Config': {}}
            and host['RestartPolicy'] == {'Name': 'no', 'MaximumRetryCount': 0})
    require(state['Running'] is running and state['Status'] == ('running' if running else 'exited')
            and state['Dead'] is False and state['Restarting'] is False and state['OOMKilled'] is False
            and state['StartedAt'] == terminal['started_at'])
    require(type(state['Pid']) is int and (state['Pid'] > 0 if running else state['Pid'] == 0))
    if not running:
        require(type(state['ExitCode']) is int and state['ExitCode'] == terminal['exit_code']
                and state['FinishedAt'] == terminal['finished_at'])


def exact_entries(path, names, directories=False):
    base.directory(path)
    require(set(p.name for p in path.iterdir()) == set(names))
    if not directories:
        require(all(not p.is_symlink() and p.is_file() for p in path.iterdir()))


def read_records(plan, expected_plan_sha):
    """Re-read every protected original record and raw log; return deterministic evidence.

    Missing/malformed/unknown records raise. A completely observed wrong stdout
    is an ordinary failed check. No original intent, terminal, log or stop record
    is synthesized or repaired here. The caller must supply the protected domain.
    """
    reads = Reads(); domain = validate_plan(plan, reads)
    root = Path(plan['trusted_root']); records = root / 'records'
    require(base.digest(reads.read(root / 'plan.json')) == hash_value(expected_plan_sha))
    require(base.strict_json(reads.original[root / 'plan.json'][0]) == plan)
    expected_set = {'run-intent.json', 'runtime.json'} | {c['id'] for c in plan['tests']}
    exact_entries(records, expected_set, directories=True)
    run = reads.json(records / 'run-intent.json'); base.fields(run,
        'format run_id plan_sha256 domain_sha256 controller_sha256 recorder_sha256 runtime_sha256 created_at')
    require(run['format'] == 'linux-quality-run-intent/1' and run['run_id'] == plan['run_id']
            and run['plan_sha256'] == expected_plan_sha and run['domain_sha256'] == plan['linux_document']['domain_sha256']
            and run['controller_sha256'] == domain['controller_sha256'] and run['recorder_sha256'] == domain['recorder_sha256'])
    started = timestamp(run['created_at'])
    runtime_raw = reads.read(records / 'runtime.json'); require(base.digest(runtime_raw) == run['runtime_sha256'])
    runtime = base.strict_json(runtime_raw); base.fields(runtime,
        'format image_sha256 python_sha256 python_version controller_sha256 recorder_sha256')
    require(runtime['format'] == 'linux-quality-runtime/1' and all(runtime[k] == domain[k] for k in runtime if k != 'format'))
    rows = []; seen_cids = set(); latest = run['created_at']; previous_end = started
    for case in plan['tests']:
        case_root = records / case['id']
        exact_entries(case_root, {'intent.json', 'terminal.json', 'boundary.json', 'stopped.json', 'cleanup.json', 'stdout', 'stderr'})
        intent_raw = reads.read(case_root / 'intent.json'); intent = base.strict_json(intent_raw)
        base.fields(intent, 'format run_id case_id operation_id plan_sha256 domain_sha256 recorder_sha256 '
                    'container_name command cwd input_sha256 created_at')
        require(intent['format'] == 'linux-quality-case-intent/1' and intent['run_id'] == plan['run_id']
                and intent['case_id'] == case['id'] and intent['operation_id'] == plan['run_id'] + ':' + case['id']
                and intent['plan_sha256'] == expected_plan_sha and intent['domain_sha256'] == run['domain_sha256']
                and intent['recorder_sha256'] == domain['recorder_sha256']
                and intent['container_name'] == container_name(expected_plan_sha, case['id'])
                and intent['command'] == command() and intent['cwd'] == '/C/' + case['id']
                and intent['input_sha256'] == base.digest(case['input'].encode()))
        terminal_raw = reads.read(case_root / 'terminal.json')
        terminal = base.strict_json(terminal_raw); base.fields(terminal,
            'format intent_sha256 state cid container_name started_at finished_at exit_code timed_out '
            'output_limit_exceeded boundary_sha256 stopped_sha256 cleanup_sha256 stdout_sha256 stdout_size stderr_sha256 stderr_size')
        require(terminal['format'] == 'linux-quality-case-terminal/1' and terminal['intent_sha256'] == base.digest(intent_raw)
                and terminal['state'] == 'complete' and terminal['container_name'] == intent['container_name']
                and terminal['timed_out'] is False and terminal['output_limit_exceeded'] is False)
        hash_value(terminal['cid']); require(terminal['cid'] not in seen_cids); seen_cids.add(terminal['cid'])
        base.integer(terminal['exit_code'], 0, 255)
        begin, end = timestamp(terminal['started_at']), timestamp(terminal['finished_at'])
        require(previous_end <= timestamp(intent['created_at']) <= begin <= end
                and (end - begin).total_seconds() <= case['timeout_seconds'])
        previous_end = end; latest = terminal['finished_at']
        snapshots = []
        for name, key, running in [('boundary.json', 'boundary_sha256', True), ('stopped.json', 'stopped_sha256', False)]:
            raw = reads.read(case_root / name); require(base.digest(raw) == hash_value(terminal[key]))
            observed = base.strict_json(raw); boundary(observed, plan, expected_plan_sha, domain, case, terminal, running)
            snapshots.append(observed)
        require(all(snapshots[0][k] == snapshots[1][k] for k in ('Id', 'Name', 'Image', 'Config', 'HostConfig', 'Mounts')))
        cleanup_raw = reads.read(case_root / 'cleanup.json')
        require(base.digest(cleanup_raw) == hash_value(terminal['cleanup_sha256']))
        cleanup = base.strict_json(cleanup_raw)
        base.fields(cleanup, 'format intent_sha256 cid stopped_sha256 recorder_sha256 state attach_exit_code '
            'stdout_eof stderr_eof remove_command remove_exit_code remove_stdout remove_stderr '
            'absent_command absent_exit_code absent_stdout absent_stderr')
        require(cleanup['format'] == 'linux-quality-case-cleanup/1' and cleanup['state'] == 'complete'
            and cleanup['intent_sha256'] == terminal['intent_sha256'] and cleanup['cid'] == terminal['cid']
            and cleanup['stopped_sha256'] == terminal['stopped_sha256']
            and cleanup['recorder_sha256'] == domain['recorder_sha256']
            and type(cleanup['attach_exit_code']) is int and cleanup['attach_exit_code'] == terminal['exit_code']
            and cleanup['stdout_eof'] is True and cleanup['stderr_eof'] is True
            and cleanup['remove_command'] == ['rm', terminal['cid']]
            and type(cleanup['remove_exit_code']) is int and cleanup['remove_exit_code'] == 0
            and cleanup['remove_stdout'] == terminal['cid'] + '\n' and cleanup['remove_stderr'] == ''
            and cleanup['absent_command'] == ['inspect', terminal['cid']]
            and type(cleanup['absent_exit_code']) is int and cleanup['absent_exit_code'] == 1
            and cleanup['absent_stdout'] == '[]\n'
            and cleanup['absent_stderr'] == 'Error: No such object: ' + terminal['cid'] + '\n')
        logs = {}
        for channel in ('stdout', 'stderr'):
            raw = reads.read(case_root / channel, base.LOG_LIMIT)
            base.integer(terminal[channel + '_size'], 0, base.LOG_LIMIT)
            require(len(raw) == terminal[channel + '_size'] and base.digest(raw) == hash_value(terminal[channel + '_sha256']))
            logs[channel] = dict(path='records/' + case['id'] + '/' + channel, size=len(raw), sha256=base.digest(raw))
        passed = terminal['exit_code'] == case['expected_exit'] and logs['stdout']['sha256'] == case['expected_stdout_sha256']
        rows.append(dict(id=case['id'], required=True, status='passed' if passed else 'failed',
            exit_code=terminal['exit_code'], signal=None, timed_out=False, output_limit_exceeded=False,
            collection_error=None, command=command(), cwd='/C/' + case['id'],
            operation_id=intent['operation_id'], container_id=terminal['cid'], container_name=intent['container_name'],
            intent_sha256=terminal['intent_sha256'], terminal_sha256=base.digest(terminal_raw),
            boundary_sha256=terminal['boundary_sha256'], stopped_sha256=terminal['stopped_sha256'],
            cleanup_sha256=terminal['cleanup_sha256'],
            input_sha256=intent['input_sha256'], expected_exit=case['expected_exit'],
            expected_stdout_sha256=case['expected_stdout_sha256'], stdout=logs['stdout'], stderr=logs['stderr'],
            skip_reason=None, started_at=terminal['started_at'], finished_at=terminal['finished_at']))
    exact_entries(records, expected_set, directories=True)
    base.verify_source(plan); reads.unchanged()
    return dict(format=EVIDENCE, evidence_id=plan['run_id'], wp_id=plan['wp_id'], wp_revision=plan['wp_revision'],
        kind='document', subject=plan['subject'], plan_sha256=expected_plan_sha, collector_sha256=plan['collector_sha256'],
        adapter='linux-fixed-document-receipts/1', state='complete', started_at=run['created_at'], finished_at=latest,
        environment=plan['environment'], source_unchanged=True, cases=rows,
        linux_document=dict(plan['linux_document'], contract_sha256=domain['contract_sha256'],
            run_intent_sha256=base.digest(reads.original[records / 'run-intent.json'][0]),
            runtime_sha256=run['runtime_sha256']),
        counts={name: sum(row['status'] == name for row in rows) for name in ('passed', 'failed', 'skipped', 'not_run')})
