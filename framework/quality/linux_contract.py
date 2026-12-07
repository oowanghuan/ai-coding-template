"""Pure fixed-document Linux receipt contract; no execution or admission.

The operator's independent trust/plan pins and an externally protected recorder
root are prerequisites. Matching JSON or Docker-shaped records cannot establish
that protection or prove a recorder was actually used. This module only binds
and rechecks original bytes; it never creates execution or stop observations.
"""
from datetime import datetime
import io
from pathlib import Path
import re
import tarfile

from framework.quality import collector as base

PLAN = 'linux-document-quality-plan/1'
EVIDENCE = 'linux-document-quality-evidence/1'
PROFILE = 'linux-fixed-document-checker/1'
SANDBOX = 'linux-fixed-document-container/1'
PLAN_V2 = 'linux-document-quality-plan/2'
EVIDENCE_V2 = 'linux-document-quality-evidence/2'
SANDBOX_V2 = 'linux-fixed-document-container/2'
BASE_IMAGE_SHA256 = 'c5815b1f22591a1e3919f8a2b5373e6b6e5f1b0c53f4050c7970e626e823ace4'
PLACEHOLDER = b'linux-quality-write-denial-placeholder/1\n'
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


def container_absent(code, stdout, stderr, cid):
    """Recognize only original-ID inspect absence; preserve both raw dialects."""
    return (type(code) is int and code == 1 and type(stdout) is bytes and stdout == b'[]\n'
        and type(stderr) is bytes and type(cid) is str and re.fullmatch('[0-9a-f]{64}', cid) is not None
        and stderr in (('error: no such object: ' + cid + '\n').encode('ascii'),
                       ('Error: No such object: ' + cid + '\n').encode('ascii')))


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
    v2 = plan['format'] == PLAN_V2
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
    domain = base.strict_json(loaded['domain.json'])
    base.fields(domain, DOMAIN_KEYS + (' base_image_sha256 image_payload prepare_manifest_sha256' if v2 else ''))
    require(domain['format'] == ('linux-document-domain/2' if v2 else 'linux-document-domain/1') and domain['profile'] == PROFILE)
    for key in ('image_sha256', 'python_sha256', 'controller_sha256', 'recorder_sha256', 'review_sha256', 'contract_sha256'):
        hash_value(domain[key])
    require(all(domain[key] == binding[key] for key in ('controller_sha256', 'recorder_sha256', 'review_sha256')))
    require(domain['container_subject_root'] == '/T/subject' and domain['container_plan'] == '/T/plan.json'
            and domain['container_scratch_root'] == '/C' and domain['python_version'] == plan['environment']['python_version'])
    if v2:
        require(domain['base_image_sha256'] == BASE_IMAGE_SHA256)
        require(domain['image_payload'] == dict(format='linux-document-image-payload/1',
            subject_manifest_sha256=plan['subject']['manifest_sha256'], placeholder=dict(
                path='/T/plan.json', role='write-denial-placeholder', sha256=base.digest(PLACEHOLDER))))
        verify_preparation(root, domain, reads, plan)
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


def verify_preparation(root, domain, reads, plan):
    """Bind the original external prepare operation; never manufacture a GO.

    A final independent domain pin covers this manifest and every original raw
    record. JSON correspondence still cannot establish who made those records.
    The candidate case image contains neither this directory nor the real plan.
    """
    directory = root / 'preparation'
    raw = reads.read(directory / 'manifest.json', 65536)
    require(base.digest(raw) == hash_value(domain['prepare_manifest_sha256']))
    manifest = base.strict_json(raw)
    base.fields(manifest, 'format operation_id base_image_sha256 image_sha256 image_payload_sha256 records')
    payload_sha = base.digest(base.canonical(domain['image_payload']))
    operation_id = plan['run_id'] + ':image'
    require(manifest['format'] == 'linux-document-preparation/1' and manifest['operation_id'] == operation_id
            and manifest['base_image_sha256'] == domain['base_image_sha256']
            and manifest['image_sha256'] == domain['image_sha256'] and manifest['image_payload_sha256'] == payload_sha)
    records = manifest['records']
    mandatory = {'operation.json','base-image.json','derived-image.json','prepare-review.json','prepare-registration.json','runtime-input.json','python-observation.json'}
    require(type(records) is dict and mandatory <= set(records) and 6 <= len(records) <= 128)
    loaded = {}; total = 0
    for name, pin in records.items():
        require(type(name) is str and (name in mandatory or re.fullmatch(r'[0-9]{2,3}\.(stdout|stderr)', name) is not None))
        data = reads.read(directory / name, 32 * 1024 * 1024 if name == '03.stdout' else 4 * 1024 * 1024); total += len(data)
        require(total <= 64 * 1024 * 1024 and base.digest(data) == hash_value(pin)); loaded[name] = data
    exact_entries(directory, set(records) | {'manifest.json'})
    op = base.strict_json(loaded['operation.json'])
    base.fields(op, 'format phase operation_id run_id case_id registration_sha256 recorder_sha256 controller_sha256 nonce '
        'state pending_effect base_image_sha256 image_payload_sha256 seed_id image_sha256 python_sha256 python_version '
        'created_at expires_at steps')
    require(op['format'] == 'linux-document-recorder-operation/1' and op['phase'] == 'prepare'
            and op['operation_id'] == operation_id and op['run_id'] == plan['run_id']
            and op['case_id'] == plan['tests'][0]['id'] and op['state'] == 'complete' and op['pending_effect'] is None)
    require(all(op[key] == domain[key] for key in ('base_image_sha256','image_sha256','python_sha256',
            'python_version','controller_sha256','recorder_sha256')) and op['image_payload_sha256'] == payload_sha)
    require(type(op['nonce']) is str and re.fullmatch('[0-9a-f]{32}', op['nonce']) is not None)
    hash_value(op['seed_id']); hash_value(op['registration_sha256'])
    require(base.digest(loaded['prepare-registration.json']) == op['registration_sha256'])
    require(timestamp(op['created_at']) < timestamp(op['expires_at']))
    registration = base.strict_json(loaded['prepare-registration.json'])
    base.fields(registration, 'format run_id case_id base_image_sha256 capsule_sha256 binding_sha256 oracle_sha256 '
        'controller_sha256 recorder_sha256 prepare_review_sha256 runtime_sha256 created_at expires_at')
    require(registration['format'] == 'linux-document-recorder-preparation/1'
        and registration['run_id'] == plan['run_id'] and registration['case_id'] == plan['tests'][0]['id']
        and all(registration[k] == plan['linux_document'][k] for k in ('capsule_sha256','binding_sha256','oracle_sha256',
            'controller_sha256','recorder_sha256')) and registration['base_image_sha256'] == domain['base_image_sha256']
        and registration['prepare_review_sha256'] == base.digest(loaded['prepare-review.json'])
        and registration['runtime_sha256'] == base.digest(loaded['runtime-input.json'])
        and timestamp(registration['created_at']) <= timestamp(op['created_at'])
        and registration['expires_at'] == op['expires_at'])
    require(0 < (timestamp(registration['expires_at']) - timestamp(registration['created_at'])).total_seconds() <= 900)
    runtime = base.strict_json(loaded['runtime-input.json'])
    base.fields(runtime, 'format base_image_sha256 python_sha256 python_version')
    require(runtime['format'] == 'linux-document-base-runtime/1'
        and all(runtime[k] == domain[k] for k in ('base_image_sha256','python_sha256','python_version')))
    require(type(op['steps']) is list and 1 <= len(op['steps']) <= 128 and all(type(row) is dict for row in op['steps']))
    images = []
    for filename, image_id in [('base-image.json',domain['base_image_sha256']),('derived-image.json',domain['image_sha256'])]:
        observed = base.strict_json(loaded[filename])
        require(type(observed) is list and len(observed) == 1 and type(observed[0]) is dict)
        image = observed[0]; require(image['Id'] == 'sha256:' + image_id and image['Os'] == 'linux')
        require(type(image.get('RootFS')) is dict and type(image.get('Config')) is dict)
        require(image['RootFS']['Type'] == 'layers' and type(image['RootFS']['Layers']) is list
                and 1 <= len(image['RootFS']['Layers']) <= 64)
        require(all(type(layer) is str and re.fullmatch('sha256:[0-9a-f]{64}', layer) for layer in image['RootFS']['Layers']))
        images.append(image)
    parent, derived = images
    require(parent['Architecture'] == derived['Architecture'] == 'arm64'
        and len(derived['RootFS']['Layers']) == len(parent['RootFS']['Layers']) + 1
        and derived['RootFS']['Layers'][:-1] == parent['RootFS']['Layers'])
    config = dict(parent['Config']); config['Labels'] = dict(config.get('Labels') or {}, **{
        'v4.operation':operation_id, 'v4.nonce':op['nonce'], 'v4.payload':payload_sha,
        'desktop.docker.io/ports.scheme':'v2'})
    normalize = lambda value: {k:v for k,v in value.items() if v not in (None,'',[],{})}
    require(normalize(derived['Config']) == normalize(config))
    verify_prepare_steps(root, plan, domain, op, loaded, reads)


def archive_member(raw, name, limit):
    """Inspect one bounded original Docker archive without extracting paths."""
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:') as archive:
            members = archive.getmembers(); require(len(members) == 1)
            item = members[0]
            require(item.name == name and item.isreg() and not item.linkname and 0 <= item.size <= limit)
            with archive.extractfile(item) as stream: value = stream.read(limit + 1)
            require(len(value) == item.size)
            return value
    except (tarfile.TarError, EOFError) as error:
        raise ValueError('invalid original archive') from error



def verify_prepare_steps(root, plan, domain, op, loaded, reads):
    """Exact fourteen original prepare calls, with original capture and effects."""
    labels = ['base-image','create-seed','seed-created','base-python-bytes','copy-fixed-payload','seed-diff',
              *(['verify-image-payload'] * 4),'seed-before-commit','commit-fixed-image','seed-after-commit','derived-image']
    require(len(op['steps']) == len(labels))
    seed = op['seed_id']; seed_name = 'v4-linux-document-input-' + op['registration_sha256'][:24]
    files = {name:reads.read(root / 'subject' / name, 1024*1024 if name == 'delivery-binding.json' else 65536)
             for name in sorted(plan['manifest'])}
    require(all(len(raw) <= 65536 for raw in files.values()))
    payload = io.BytesIO()
    with tarfile.open(fileobj=payload, mode='w', format=tarfile.USTAR_FORMAT) as archive:
        for name in ('T','T/subject','C'):
            item = tarfile.TarInfo(name); item.type = tarfile.DIRTYPE; item.mode = 0o755; archive.addfile(item)
        for name, data in sorted(dict({'T/plan.json':PLACEHOLDER}, **{'T/subject/'+k:v for k,v in files.items()}).items()):
            item = tarfile.TarInfo(name); item.mode = 0o444; item.size = len(data); archive.addfile(item,io.BytesIO(data))
    copied = [('/T/plan.json',PLACEHOLDER)] + [('/T/subject/'+k,v) for k,v in files.items()]
    commands = [['image','inspect','sha256:'+domain['base_image_sha256']],
        ['create','--name',seed_name,'--pull=never','--network=none','--cap-drop=ALL','--security-opt=no-new-privileges:true',
         '--label','v4.operation='+op['operation_id'],'--label','v4.nonce='+op['nonce'],
         '--label','v4.payload='+op['image_payload_sha256'],'sha256:'+domain['base_image_sha256']],
        ['inspect',seed],['cp',seed+':/usr/bin/python3.12','-'],['cp','-a','-',seed+':/'],['diff',seed],
        *[['cp',seed+':'+name,'-'] for name,_ in copied],['inspect',seed],['commit',seed],['inspect',seed],
        ['image','inspect','sha256:'+domain['image_sha256']]]
    prefix = None
    for index, row in enumerate(op['steps']):
        base.fields(row,'index label argv input_sha256 state exit_code stdout_sha256 stderr_sha256 stdout_size stderr_size stdout_eof stderr_eof error_type')
        require(type(row['index']) is int and row['index'] == index and row['label'] == labels[index]
            and row['state'] == 'returned' and type(row['exit_code']) is int and row['exit_code'] == 0
            and row['stdout_eof'] is True and row['stderr_eof'] is True and row['error_type'] is None)
        argv = row['argv']; require(type(argv) is list and len(argv) <= 40 and all(type(x) is str and len(x) <= 4096 for x in argv))
        if prefix is None:
            prefix = argv[:5]
            require(len(prefix) == 5 and prefix[0:2] == ['/usr/local/bin/docker','--host']
                and prefix[2].startswith('unix:///') and prefix[2].endswith('/.docker/run/docker.sock')
                and prefix[3:] == ['--config',str(root.parent/'docker-config')])
        require(argv == prefix + commands[index])
        require(row['input_sha256'] == base.digest(payload.getvalue() if index == 4 else b''))
        for channel in ('stdout','stderr'):
            name = '%02d.%s' % (index,channel)
            require(name in loaded and base.digest(loaded[name]) == hash_value(row[channel+'_sha256']))
            require(type(row[channel+'_size']) is int and row[channel+'_size'] == len(loaded[name]))
    expected_logs = {'%02d.%s' % (i,c) for i in range(14) for c in ('stdout','stderr')}
    require({name for name in loaded if re.fullmatch(r'[0-9]{2,3}\.(stdout|stderr)',name)} == expected_logs)
    require(loaded['00.stdout'] == loaded['base-image.json'] and loaded['13.stdout'] == loaded['derived-image.json']
        and loaded['01.stdout'] == (seed+'\n').encode() and loaded['11.stdout'] == ('sha256:'+domain['image_sha256']+'\n').encode())
    for index in (2,10,12):
        values = base.strict_json(loaded['%02d.stdout'%index]); require(type(values) is list and len(values) == 1)
        item = values[0]; state = item['State']; host = item['HostConfig']; labels_seen = item['Config']['Labels']
        require(item['Id'] == seed and item['Name'] == '/'+seed_name and item['Image'] == 'sha256:'+domain['base_image_sha256']
            and state['Status'] == 'created' and state['Running'] is False and type(state['Pid']) is int and state['Pid'] == 0
            and state['StartedAt'] == '0001-01-01T00:00:00Z' and not item['Mounts']
            and labels_seen.get('v4.operation') == op['operation_id'] and labels_seen.get('v4.nonce') == op['nonce']
            and labels_seen.get('v4.payload') == op['image_payload_sha256'] and host['NetworkMode'] == 'none'
            and host['Privileged'] is False and not host.get('Binds') and not host.get('VolumesFrom'))
    expected_diff = {'A '+name for name in ['/T','/T/subject','/T/plan.json','/C',*['/T/subject/'+k for k in files]]}
    rows = loaded['05.stdout'].decode().splitlines(); require(len(rows) == len(expected_diff) and set(rows) == expected_diff)
    for index,(name,data) in enumerate(copied,6):
        require(archive_member(loaded['%02d.stdout'%index],Path(name).name,65536) == data)
    binary = archive_member(loaded['03.stdout'],'python3.12',24*1024*1024)
    require(base.digest(binary) == domain['python_sha256'])
    observed = base.strict_json(loaded['python-observation.json'])
    base.fields(observed,'format base_image_sha256 path archive_record archive_sha256 member_sha256 size')
    require(type(observed['size']) is int)
    require(observed == dict(format='linux-document-python-observation/1',base_image_sha256=domain['base_image_sha256'],
        path='/usr/bin/python3.12',archive_record='03.stdout',archive_sha256=base.digest(loaded['03.stdout']),
        member_sha256=base.digest(binary),size=len(binary)))


def record_registration(root, domain, plan, plan_sha, reads, expected_trust_sha):
    raw = reads.read(root / 'record-registration.json', 65536)
    value = base.strict_json(raw)
    base.fields(value, 'format run_id case_id prepare_manifest_sha256 plan_sha256 domain_sha256 oracle_sha256 '
        'review_sha256 controller_sha256 recorder_sha256 trust_sha256 created_at expires_at')
    require(value['format'] == 'linux-document-recorder-registration/1' and value['run_id'] == plan['run_id']
        and value['case_id'] == plan['tests'][0]['id'] and value['plan_sha256'] == plan_sha
        and value['prepare_manifest_sha256'] == domain['prepare_manifest_sha256']
        and all(value[k] == plan['linux_document'][k] for k in ('domain_sha256','oracle_sha256','review_sha256',
            'controller_sha256','recorder_sha256')))
    hash_value(value['trust_sha256'])
    if expected_trust_sha is not None: require(value['trust_sha256'] == hash_value(expected_trust_sha))
    original = reads.json(root / 'preparation/prepare-registration.json')
    require(timestamp(original['created_at']) <= timestamp(value['created_at']) < timestamp(value['expires_at'])
        <= timestamp(original['expires_at']))
    require(0 < (timestamp(value['expires_at']) - timestamp(value['created_at'])).total_seconds() <= 900)
    return value, base.digest(raw)


def verify_record_operation(root, plan, plan_sha, domain, registration, registration_sha, terminal, cleanup, reads):
    raw = reads.read(root/'record-operation.json'); require(base.digest(raw) == hash_value(terminal['operation_sha256']))
    op = base.strict_json(raw)
    base.fields(op,'format phase operation_id run_id case_id registration_sha256 nonce state pending_effect created_at expires_at cid steps')
    case = plan['tests'][0]; cid = terminal['cid']; name = container_name(plan_sha,case['id'])
    require(op['format'] == 'linux-document-recorder-operation/1' and op['phase'] == 'record'
        and op['operation_id'] == plan['run_id']+':'+case['id'] and op['run_id'] == plan['run_id'] and op['case_id'] == case['id']
        and op['registration_sha256'] == registration_sha and op['state'] == 'complete' and op['pending_effect'] is None
        and op['cid'] == cid and op['expires_at'] == registration['expires_at']
        and timestamp(registration['created_at']) <= timestamp(op['created_at']) < timestamp(op['expires_at']))
    require(type(op['nonce']) is str and re.fullmatch('[0-9a-f]{32}',op['nonce']) is not None)
    args = ['create','-i','--name',name,'--pull=never','--network=none','--read-only','--user','65534:65534',
        '--cap-drop=ALL','--security-opt=no-new-privileges:true','--pids-limit=32','--memory=256m','--memory-swap=256m',
        '--cpus=1','--shm-size=16m','--log-driver=none','--tmpfs','/C/'+case['id']+':rw,noexec,nosuid,nodev,size=16m,mode=700,uid=65534,gid=65534',
        '--hostname','v4-quality-case','--workdir','/C/'+case['id'],'--entrypoint','/usr/bin/python3',
        '--label','v4.run='+plan['run_id'],'--label','v4.case='+case['id'],'--label','v4.plan='+plan_sha,
        '--label','v4.recorder='+domain['recorder_sha256'],'--label','v4.nonce='+op['nonce']]
    for key,value in environment(case['id']).items(): args += ['--env',key+'='+value]
    args += ['sha256:'+domain['image_sha256'],'-I','-B','-S','/T/subject/check.py']
    commands = [args,['inspect',cid],['start','-ai',cid],['inspect',cid],['rm',cid],['inspect',cid]]
    labels = ['create-case','created-case','start-case','stopped-case','remove-case','confirm-case-absence']
    require(type(op['steps']) is list and len(op['steps']) == 6)
    logs = root/'record-logs'; exact_entries(logs,{'%02d.%s'%(i,c) for i in range(6) for c in ('stdout','stderr')})
    captured = {}; prefix = None
    for index,row in enumerate(op['steps']):
        base.fields(row,'index label argv input_sha256 state exit_code stdout_sha256 stderr_sha256 stdout_size stderr_size stdout_eof stderr_eof error_type')
        require(type(row['index']) is int and row['index'] == index and row['label'] == labels[index]
            and row['state'] == 'returned' and type(row['exit_code']) is int
            and row['exit_code'] == (terminal['exit_code'] if index == 2 else 1 if index == 5 else 0)
            and row['stdout_eof'] is True and row['stderr_eof'] is True and row['error_type'] is None
            and row['input_sha256'] == base.digest(b''))
        argv = row['argv']; require(type(argv) is list and len(argv) <= 96 and all(type(x) is str and len(x) <= 4096 for x in argv))
        if prefix is None:
            prefix = argv[:5]
            require(len(prefix) == 5 and prefix[:2] == ['/usr/local/bin/docker','--host']
                and prefix[2].startswith('unix:///') and prefix[2].endswith('/.docker/run/docker.sock')
                and prefix[3:] == ['--config',str(root.parent/'docker-config')])
        require(argv == prefix+commands[index])
        for channel in ('stdout','stderr'):
            data = reads.read(logs/('%02d.%s'%(index,channel)),base.LOG_LIMIT if index == 2 else 4*1024*1024)
            require(type(row[channel+'_size']) is int and row[channel+'_size'] == len(data)
                and base.digest(data) == hash_value(row[channel+'_sha256']))
            captured[index,channel] = data
    require(captured[0,'stdout'] == (cid+'\n').encode())
    case_root = root/'records'/case['id']
    for index,filename in [(1,'created.json'),(3,'stopped.json')]:
        require(captured[index,'stdout'] == reads.read(case_root/filename))
        snapshots = base.strict_json(captured[index,'stdout'])
        require(type(snapshots) is list and len(snapshots) == 1 and snapshots[0]['Config']['Labels'].get('v4.nonce') == op['nonce'])
    for channel in ('stdout','stderr'):
        require(captured[2,channel] == reads.read(case_root/channel,base.LOG_LIMIT))
        require(captured[4,channel] == cleanup['remove_'+channel].encode()
            and captured[5,channel] == cleanup['absent_'+channel].encode())
    return base.digest(raw)


def validate_plan(plan, reads=None):
    reads = Reads() if reads is None else reads
    base.fields(plan, PLAN_KEYS)
    require(plan['format'] in (PLAN, PLAN_V2) and plan['kind'] == 'document' and plan['entrypoint'] == 'check.py')
    v2 = plan['format'] == PLAN_V2
    require(all(type(plan[k]) is str and base.ID.fullmatch(plan[k]) is not None for k in ('run_id', 'wp_id')))
    base.integer(plan['wp_revision'], 1, 2**31); hash_value(plan['collector_sha256'])
    root, scratch, source = (base.directory(plan[k]) for k in ('trusted_root', 'scratch_root', 'subject_root'))
    require(root != scratch and root not in scratch.parents and scratch not in root.parents and source == root / 'subject')
    require(type(plan['manifest']) is dict and set(plan['manifest']) == {'artifact.txt', 'check.py', 'delivery-binding.json'})
    base.fields(plan['environment'], 'platform python python_version sandbox')
    require(plan['environment']['platform'] == 'linux' and plan['environment']['python'] == '/usr/bin/python3'
            and plan['environment']['sandbox'] == (SANDBOX_V2 if v2 else SANDBOX)
            and type(plan['environment']['python_version']) is str and 0 < len(plan['environment']['python_version']) <= 100)
    binding = plan['linux_document']; base.fields(binding, 'profile record_root ' + PIN_KEYS.replace('collector_sha256 ', ''))
    require(binding['profile'] == PROFILE and binding['record_root'] == str(root / 'records'))
    for key in PIN_KEYS.split():
        if key != 'collector_sha256': hash_value(binding[key])
    require(type(plan['tests']) is list and 1 <= len(plan['tests']) <= 32)
    if v2: require(len(plan['tests']) == 1)
    ids = set(); budget = 0
    for case in plan['tests']:
        base.fields(case, 'id required input expected_exit expected_stdout_sha256 timeout_seconds skip_reason')
        require(type(case['id']) is str and base.ID.fullmatch(case['id']) is not None and case['id'] not in ids)
        ids.add(case['id']); base.integer(case['timeout_seconds'], 1, 30); budget += case['timeout_seconds']
        require(case['required'] is True and case['skip_reason'] is None and type(case['expected_exit']) is int
                and case['expected_exit'] == 0 and type(case['input']) is str and len(case['input'].encode()) <= 65536)
        if v2: require(case['input'] == '')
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
    require(state['Dead'] is False and state['Restarting'] is False and state['OOMKilled'] is False)
    if plan['format'] == PLAN_V2 and running:
        # v2's first snapshot is genuinely BEFORE start. It is never converted
        # into a Running observation, even if the case exits immediately.
        require(state['Running'] is False and state['Status'] == 'created'
                and type(state['Pid']) is int and state['Pid'] == 0
                and state['StartedAt'] == '0001-01-01T00:00:00Z')
    else:
        require(state['Running'] is running and state['Status'] == ('running' if running else 'exited')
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


def read_records(plan, expected_plan_sha, expected_trust_sha=None):
    """Re-read every protected original record and raw log; return deterministic evidence.

    Missing/malformed/unknown records raise. A completely observed wrong stdout
    is an ordinary failed check. No original intent, terminal, log or stop record
    is synthesized or repaired here. The caller must supply the protected domain.
    """
    reads = Reads(); domain = validate_plan(plan, reads)
    v2 = plan['format'] == PLAN_V2
    suffix = '/2' if v2 else '/1'
    first_name, first_hash = ('created.json', 'created_sha256') if v2 else ('boundary.json', 'boundary_sha256')
    root = Path(plan['trusted_root']); records = root / 'records'
    require(base.digest(reads.read(root / 'plan.json')) == hash_value(expected_plan_sha))
    require(base.strict_json(reads.original[root / 'plan.json'][0]) == plan)
    if v2:
        registration, registration_sha = record_registration(root, domain, plan, expected_plan_sha, reads, expected_trust_sha)
    expected_set = {'run-intent.json', 'runtime.json'} | {c['id'] for c in plan['tests']}
    exact_entries(records, expected_set, directories=True)
    run = reads.json(records / 'run-intent.json'); base.fields(run,
        'format run_id plan_sha256 domain_sha256 controller_sha256 recorder_sha256 runtime_sha256 created_at')
    require(run['format'] == 'linux-quality-run-intent' + suffix and run['run_id'] == plan['run_id']
            and run['plan_sha256'] == expected_plan_sha and run['domain_sha256'] == plan['linux_document']['domain_sha256']
            and run['controller_sha256'] == domain['controller_sha256'] and run['recorder_sha256'] == domain['recorder_sha256'])
    started = timestamp(run['created_at'])
    runtime_raw = reads.read(records / 'runtime.json'); require(base.digest(runtime_raw) == run['runtime_sha256'])
    runtime = base.strict_json(runtime_raw); base.fields(runtime,
        'format image_sha256 python_sha256 python_version controller_sha256 recorder_sha256'
        + (' base_image_sha256 image_payload_sha256 prepare_manifest_sha256 registration_sha256 '
           'python_version_source python_sha256_source runtime_input_sha256 python_observation_sha256' if v2 else ''))
    require(runtime['format'] == 'linux-quality-runtime' + suffix)
    require(all(runtime[k] == domain[k] for k in runtime if k not in ('format', 'image_payload_sha256','registration_sha256',
        'python_version_source','python_sha256_source','runtime_input_sha256','python_observation_sha256')))
    if v2:
        require(runtime['image_payload_sha256'] == base.digest(base.canonical(domain['image_payload']))
            and runtime['registration_sha256'] == registration_sha
            and timestamp(registration['created_at']) <= started < timestamp(registration['expires_at']))
        require(runtime['python_version_source'] == 'external-runtime-input'
            and runtime['python_sha256_source'] == 'never-started-image-file'
            and runtime['runtime_input_sha256'] == base.digest(reads.read(root/'preparation/runtime-input.json'))
            and runtime['python_observation_sha256'] == base.digest(reads.read(root/'preparation/python-observation.json')))
    rows = []; seen_cids = set(); latest = run['created_at']; previous_end = started
    for case in plan['tests']:
        case_root = records / case['id']
        exact_entries(case_root, {'intent.json', 'terminal.json', first_name, 'stopped.json', 'cleanup.json', 'stdout', 'stderr'})
        intent_raw = reads.read(case_root / 'intent.json'); intent = base.strict_json(intent_raw)
        base.fields(intent, 'format run_id case_id operation_id plan_sha256 domain_sha256 recorder_sha256 '
                    'container_name command cwd input_sha256 created_at')
        require(intent['format'] == 'linux-quality-case-intent' + suffix and intent['run_id'] == plan['run_id']
                and intent['case_id'] == case['id'] and intent['operation_id'] == plan['run_id'] + ':' + case['id']
                and intent['plan_sha256'] == expected_plan_sha and intent['domain_sha256'] == run['domain_sha256']
                and intent['recorder_sha256'] == domain['recorder_sha256']
                and intent['container_name'] == container_name(expected_plan_sha, case['id'])
                and intent['command'] == command() and intent['cwd'] == '/C/' + case['id']
                and intent['input_sha256'] == base.digest(case['input'].encode()))
        terminal_raw = reads.read(case_root / 'terminal.json')
        terminal = base.strict_json(terminal_raw); base.fields(terminal,
            'format intent_sha256 state cid container_name started_at finished_at exit_code timed_out '
            'output_limit_exceeded stopped_sha256 cleanup_sha256 stdout_sha256 stdout_size stderr_sha256 stderr_size ' + first_hash
            + (' operation_sha256' if v2 else ''))
        require(terminal['format'] == 'linux-quality-case-terminal' + suffix and terminal['intent_sha256'] == base.digest(intent_raw)
                and terminal['state'] == 'complete' and terminal['container_name'] == intent['container_name']
                and terminal['timed_out'] is False and terminal['output_limit_exceeded'] is False)
        hash_value(terminal['cid']); require(terminal['cid'] not in seen_cids); seen_cids.add(terminal['cid'])
        base.integer(terminal['exit_code'], 0, 255)
        begin, end = timestamp(terminal['started_at']), timestamp(terminal['finished_at'])
        if v2: require(terminal['started_at'] != '0001-01-01T00:00:00Z' and terminal['finished_at'] != '0001-01-01T00:00:00Z'
                       and end <= timestamp(registration['expires_at']))
        require(previous_end <= timestamp(intent['created_at']) <= begin <= end
                and (end - begin).total_seconds() <= case['timeout_seconds'])
        previous_end = end; latest = terminal['finished_at']
        snapshots = []
        for name, key, running in [(first_name, first_hash, True), ('stopped.json', 'stopped_sha256', False)]:
            raw = reads.read(case_root / name); require(base.digest(raw) == hash_value(terminal[key]))
            observed = base.strict_json(raw)
            if v2:
                require(type(observed) is list and len(observed) == 1 and type(observed[0]) is dict)
                observed = observed[0]  # Original Docker stdout stays an array on disk.
            boundary(observed, plan, expected_plan_sha, domain, case, terminal, running)
            snapshots.append(observed)
        require(all(snapshots[0][k] == snapshots[1][k] for k in ('Id', 'Name', 'Image', 'Config', 'HostConfig', 'Mounts')))
        if v2:
            require(snapshots[0]['Created'] == snapshots[1]['Created']
                and timestamp(intent['created_at']) <= timestamp(snapshots[0]['Created']) <= begin)
        cleanup_raw = reads.read(case_root / 'cleanup.json')
        require(base.digest(cleanup_raw) == hash_value(terminal['cleanup_sha256']))
        cleanup = base.strict_json(cleanup_raw)
        base.fields(cleanup, 'format intent_sha256 cid stopped_sha256 recorder_sha256 state attach_exit_code '
            'stdout_eof stderr_eof remove_command remove_exit_code remove_stdout remove_stderr '
            'absent_command absent_exit_code absent_stdout absent_stderr')
        require(cleanup['format'] == 'linux-quality-case-cleanup' + suffix and cleanup['state'] == 'complete'
            and cleanup['intent_sha256'] == terminal['intent_sha256'] and cleanup['cid'] == terminal['cid']
            and cleanup['stopped_sha256'] == terminal['stopped_sha256']
            and cleanup['recorder_sha256'] == domain['recorder_sha256']
            and type(cleanup['attach_exit_code']) is int and cleanup['attach_exit_code'] == terminal['exit_code']
            and cleanup['stdout_eof'] is True and cleanup['stderr_eof'] is True
            and cleanup['remove_command'] == ['rm', terminal['cid']]
            and type(cleanup['remove_exit_code']) is int and cleanup['remove_exit_code'] == 0
            and cleanup['remove_stdout'] == terminal['cid'] + '\n' and cleanup['remove_stderr'] == ''
            and cleanup['absent_command'] == ['inspect', terminal['cid']]
            and type(cleanup['absent_stdout']) is str and type(cleanup['absent_stderr']) is str
            and container_absent(cleanup['absent_exit_code'], cleanup['absent_stdout'].encode('utf-8'),
                cleanup['absent_stderr'].encode('utf-8'), terminal['cid']))
        logs = {}
        for channel in ('stdout', 'stderr'):
            raw = reads.read(case_root / channel, base.LOG_LIMIT)
            base.integer(terminal[channel + '_size'], 0, base.LOG_LIMIT)
            require(len(raw) == terminal[channel + '_size'] and base.digest(raw) == hash_value(terminal[channel + '_sha256']))
            logs[channel] = dict(path='records/' + case['id'] + '/' + channel, size=len(raw), sha256=base.digest(raw))
        if v2:
            record_operation_sha = verify_record_operation(root, plan, expected_plan_sha, domain, registration,
                registration_sha, terminal, cleanup, reads)
        passed = terminal['exit_code'] == case['expected_exit'] and logs['stdout']['sha256'] == case['expected_stdout_sha256']
        rows.append(dict(id=case['id'], required=True, status='passed' if passed else 'failed',
            exit_code=terminal['exit_code'], signal=None, timed_out=False, output_limit_exceeded=False,
            collection_error=None, command=command(), cwd='/C/' + case['id'],
            operation_id=intent['operation_id'], container_id=terminal['cid'], container_name=intent['container_name'],
            intent_sha256=terminal['intent_sha256'], terminal_sha256=base.digest(terminal_raw),
            **{first_hash:terminal[first_hash]}, stopped_sha256=terminal['stopped_sha256'],
            cleanup_sha256=terminal['cleanup_sha256'],
            **({'record_operation_sha256':record_operation_sha} if v2 else {}),
            input_sha256=intent['input_sha256'], expected_exit=case['expected_exit'],
            expected_stdout_sha256=case['expected_stdout_sha256'], stdout=logs['stdout'], stderr=logs['stderr'],
            skip_reason=None, started_at=terminal['started_at'], finished_at=terminal['finished_at']))
    exact_entries(records, expected_set, directories=True)
    base.verify_source(plan); reads.unchanged()
    return dict(format=EVIDENCE_V2 if v2 else EVIDENCE, evidence_id=plan['run_id'], wp_id=plan['wp_id'], wp_revision=plan['wp_revision'],
        kind='document', subject=plan['subject'], plan_sha256=expected_plan_sha, collector_sha256=plan['collector_sha256'],
        adapter='linux-fixed-document-receipts' + suffix, state='complete', started_at=run['created_at'], finished_at=latest,
        environment=plan['environment'], source_unchanged=True, cases=rows,
        linux_document=dict(plan['linux_document'], contract_sha256=domain['contract_sha256'],
            run_intent_sha256=base.digest(reads.original[records / 'run-intent.json'][0]),
            runtime_sha256=run['runtime_sha256'],
            **({'prepare_manifest_sha256':domain['prepare_manifest_sha256'],
                'image_payload_sha256':base.digest(base.canonical(domain['image_payload'])),
                'base_image_sha256':domain['base_image_sha256'], 'image_sha256':domain['image_sha256'],
                'record_registration_sha256':registration_sha,'registered_trust_sha256':registration['trust_sha256']} if v2 else {})),
        counts={name: sum(row['status'] == name for row in rows) for name in ('passed', 'failed', 'skipped', 'not_run')})
