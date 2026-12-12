"""Trusted fixed native invocation/checkpoint -> eight checker input files.

No checker, model, cgroup mutation, recovery, handoff, submit or acceptance.
The exact external review is supplied by trusted application wiring; matching
its hash does not authenticate its author or establish execution admission.
Snapshots and domain observations remain provisional, with unknowns retained.
"""
import copy
import os
from pathlib import Path
import re
import stat

from framework.adapters import native_cgroup
from framework.adapters.invocation import ProcessExecutor
from framework.adapters.preservation import preserve_invocation, unknown_invocation
from framework.adapters.runspec import ID
from framework.adapters.store_binding import StoreBinding
from framework.local import handoff
from framework.local.launch_driver import no_links, read_file
from framework.local.storage import canonical, fingerprint, safe_path
from framework.local.store import find
from framework.recovery import checkpoint
from framework.lite.native_task import PROFILE, ARTIFACT, PROMPT, ORACLE_SHA256
from framework.quality.expense_checker import PYTHON_SHA, BWRAP_SHA

DOMAIN_NAMES = ('domain-intent', 'domain-created', 'limits-intent', 'limits-observed', 'fork-intent',
                'join-intent', 'joined', 'release-intent', 'stop-intent', 'empty-observed', 'remove-intent', 'removed')
DOMAIN_EXTRA = ('external-stop-intent', 'external-empty-observed', 'external-remove-intent', 'external-stop-result')
INPUT_NAMES = frozenset(('expense-check.json', 'subject/expense_summary.py', 'acceptance-cases.json',
    'source-receipt.json', 'domain-review.json', 'checkpoint.json', 'checkpoint-record.json', 'binding.json'))
MAX_ARTIFACT = 65536


def validate_observation(value):
    """Strict persisted shape; data never constructs a trusted bridge."""
    require(type(value) is dict and set(value)=={'format','spec','attempt','result'}
            and value['format']=='native-checker-capture/1')
    spec=value['spec']
    require(type(spec) is dict and set(spec)=={'format','project_root','export_root','domain_root',
        'oracle_sha256','checker_domain_review_sha256','python_sha256','bwrap_sha256'}
        and spec['format']=='native-capture-spec/1')
    for key in ('project_root','export_root','domain_root'):
        require(type(spec[key]) is str and Path(spec[key]).is_absolute())
    for key in ('oracle_sha256','checker_domain_review_sha256','python_sha256','bwrap_sha256'):
        require(type(spec[key]) is str and native_cgroup.HASH.fullmatch(spec[key]))
    require(spec['oracle_sha256']==ORACLE_SHA256 and spec['python_sha256']==PYTHON_SHA and spec['bwrap_sha256']==BWRAP_SHA)
    attempt=value['attempt']; result=value['result']
    if attempt is None:
        require(result is None); return
    require(type(attempt) is dict and set(attempt)=={'format','operation_id','preservation_operation_id',
        'invocation_id','authority','binding_sha256','invocation_intent_sha256','spec_sha256','flow_sha256',
        'launch_operations_sha256','source_receipt_sha256','artifact_sha256','stdout_sha256','stderr_sha256','domain_raw_sha256','originals_sha256'}
        and attempt['format']=='native-capture-request/1' and attempt['spec_sha256']==fingerprint(spec))
    for key in ('operation_id','preservation_operation_id','invocation_id'):
        require(type(attempt[key]) is str and ID.fullmatch(attempt[key]))
    authority=attempt['authority']
    require(type(authority) is dict and set(authority)=={'assignment_id','workspace_id','epoch','token'}
        and all(type(authority[k]) is str and re.fullmatch(r'[A-Za-z0-9_.:-]{1,160}',authority[k]) for k in ('assignment_id','workspace_id'))
        and all(type(authority[k]) is int and authority[k]>0 for k in ('epoch','token')))
    for key,pin in attempt.items():
        if key.endswith('_sha256') and key not in ('domain_raw_sha256','originals_sha256'):require(type(pin) is str and native_cgroup.HASH.fullmatch(pin))
    pins=attempt['domain_raw_sha256']
    service=set(native_cgroup.SERVICE_FILES)&set(pins) if type(pins) is dict else set()
    require(not service or service==set(native_cgroup.SERVICE_FILES))
    require(type(pins) is dict and set(DOMAIN_NAMES)<=set(pins)<=set(DOMAIN_NAMES+DOMAIN_EXTRA+native_cgroup.SERVICE_FILES)
            and all(type(pin) is str and native_cgroup.HASH.fullmatch(pin) for pin in pins.values()))
    pins=attempt['originals_sha256']
    require(type(pins) is dict and set(pins)=={'launch-config.json','launches.json','stdin.txt','launch-review.json','invocation-record.json'}
            and all(type(pin) is str and native_cgroup.HASH.fullmatch(pin) for pin in pins.values()))
    if result is None:return
    require(type(result) is dict and set(result)=={'format','operation_id','relative_path','files_sha256',
        'input_manifest_sha256','checkpoint_id','checkpoint_manifest_sha256','artifact_sha256','preservation',
        'provisional','writer_stop_confirmed','checker_executed','recovery_authorized','submitted','engineering_accepted'}
        and result['format']=='native-checker-inputs/1' and result['operation_id']==attempt['operation_id']
        and result['relative_path']=='capture-'+fingerprint(attempt['operation_id'])
        and result['artifact_sha256']==attempt['artifact_sha256'] and result['provisional'] is True)
    require(all(result[k] is False for k in ('writer_stop_confirmed','checker_executed','recovery_authorized','submitted','engineering_accepted')))
    for key in ('files_sha256','input_manifest_sha256','checkpoint_manifest_sha256','artifact_sha256'):
        require(type(result[key]) is str and native_cgroup.HASH.fullmatch(result[key]))
    require(type(result['checkpoint_id']) is str and re.fullmatch(r'checkpoint-[a-z0-9-]+',result['checkpoint_id']))
    saved=result['preservation']
    require(type(saved) is dict and saved.get('operation_id')==attempt['preservation_operation_id']
        and saved.get('checkpoint_id')==result['checkpoint_id'] and saved.get('invocation_id')==attempt['invocation_id']
        and saved.get('manifest_sha256')==result['checkpoint_manifest_sha256'] and saved.get('provisional') is True
        and saved.get('writer_stop_confirmed') is False and saved.get('engineering_accepted') is False)


def validate_transition(previous,current):
    """A valid hash chain cannot erase an original capture attempt or result."""
    if current is not None:validate_observation(current)
    if previous is None:return
    validate_observation(previous)
    require(current is not None and equal(previous['spec'],current['spec']))
    for key in ('attempt','result'):
        if previous[key] is not None:require(equal(previous[key],current[key]))


def require(value):
    if not value: raise ValueError('original native capture binding unresolved')


def digest(raw):
    return checkpoint.digest(raw)


def equal(left, right):
    return canonical(left) == canonical(right)


def private_directory(path):
    path = no_links(path, directory=True)
    info = path.stat()
    require(info.st_uid == os.geteuid() and not stat.S_IMODE(info.st_mode) & 0o077)
    return path


def sync_directory(path):
    fd = checkpoint.open_directory(path)
    try: os.fsync(fd)
    finally: os.close(fd)


def mkdir_new(path):
    no_links(path.parent, directory=True)
    path.mkdir(mode=0o700)
    sync_directory(path.parent)


def write_new(path, raw, *, executable=False):
    parent = checkpoint.open_directory(path.parent)
    try:
        checkpoint.write_file(parent, path.name, raw, executable=executable)
        os.fsync(parent)
    finally: os.close(parent)


def snapshot_file(root, relative, limit):
    checkpoint.relative(relative)
    path = safe_path(root, relative)
    parent = checkpoint.open_directory(path.parent)
    try: return checkpoint.read_regular(parent, path.name, limit)[0]
    finally: os.close(parent)


class NativeCaptureBridge:
    """Concrete protected file producer; construction is never execution GO.

    roots/review/oracle come only from the trusted caller. The browser cannot
    supply any of them. No new authority registry or replacement Store exists.
    This object is re-supplied on restore; its stored spec cannot instantiate it.
    """
    def __init__(self, *, project_root, export_root, oracle_bytes,
                 checker_domain_review_bytes, checker_domain_review_sha256):
        self.root = no_links(project_root, directory=True)
        self.export_root = private_directory(export_root)
        require(self.root != self.export_root and self.root not in self.export_root.parents
                and self.export_root not in self.root.parents)
        require(type(oracle_bytes) is bytes and digest(oracle_bytes) == ORACLE_SHA256)
        require(type(checker_domain_review_bytes) is bytes and 0 < len(checker_domain_review_bytes) <= 65536
                and digest(checker_domain_review_bytes) == checker_domain_review_sha256)
        self.oracle = bytes(oracle_bytes)
        self.review = bytes(checker_domain_review_bytes)
        self.domain_root = native_cgroup.BASE / 'domain'
        self.spec = dict(format='native-capture-spec/1', project_root=str(self.root), export_root=str(self.export_root),
            domain_root=str(self.domain_root), oracle_sha256=ORACLE_SHA256,
            checker_domain_review_sha256=checker_domain_review_sha256,
            python_sha256=PYTHON_SHA, bwrap_sha256=BWRAP_SHA)
        self.binding = fingerprint(self.spec)

    def _sources(self, executor, record):
        require(type(executor) is ProcessExecutor and isinstance(executor.reservations, StoreBinding)
                and executor.reservations.store.root == self.root)
        for protected in (executor.root,Path(executor.launch_domain),native_cgroup.BASE,self.domain_root):
            require(self.export_root!=protected and self.export_root not in protected.parents
                    and protected not in self.export_root.parents)
        # Do not promote bounded/partial stdout to a complete provider result.
        require(record['state'] == 'exited' and type(record['exit_code']) is int and record['exit_code'] == 0
                and not record.get('native_partial_capture') and record['binding_sha256'] == executor.binding)
        descriptor = dict(argv=list(executor.argv), cwd=str(executor.cwd), environment=executor.environment,
            pins=executor.pins, selection=executor.selection, launch_domain=executor.launch_domain)
        binding_raw = canonical(descriptor)
        require(digest(binding_raw) == executor.binding)
        logs = {}
        for name in ('stdout', 'stderr'):
            pin = record[name + '_sha256']
            require(type(pin) is str and native_cgroup.HASH.fullmatch(pin))
            raw = read_file(executor.root / (record['invocation_id'] + '.' + name), limit=1048576)
            require(digest(raw) == pin)
            logs[name] = raw
        state = executor.reservations.store.inspect()['state']
        workspace = state['workspaces'][record['authority']['workspace_id']]
        grant = find(state['snapshot']['authorizations'],
            find(state['snapshot']['work_packages'], record['work_package_id'])['authorization_ref'])
        config_raw = native_cgroup.read_regular(native_cgroup.CONFIG)
        reservations_raw = native_cgroup.read_regular(Path(executor.launch_domain) / 'launches.json')
        stdin_raw = read_file(executor.root / (record['invocation_id'] + '.stdin'), limit=65536)
        launch_review_raw = native_cgroup.read_regular(native_cgroup.REVIEW)
        invocation_raw = read_file(executor.root / (record['invocation_id'] + '.json'),limit=1048576)
        require(equal(native_cgroup.strict_json(invocation_raw),record))
        registration = native_cgroup.original_registration(config_raw, record,
            native_cgroup.strict_json(reservations_raw), stdin_raw, terminal_observation=True)
        require(equal(registration['authority'], record['authority'])
                and registration['expires_at'] == grant['expires_at']
                and registration['workspace'] == str(executor.cwd)
                and record['stdin_sha256'] == digest(PROMPT.encode())
                and digest(launch_review_raw) == registration['review_sha256'])
        observed = native_cgroup.observe_domain(self.domain_root,
            registration_sha256=digest(native_cgroup.canonical(registration)))
        require(equal(observed['registration'], registration))
        names=DOMAIN_NAMES+(native_cgroup.SERVICE_FILES if native_cgroup.version(registration)==2 else ())
        domain_raw = {name: native_cgroup.read_regular(self.domain_root / (name + '.json')) for name in names}
        require(digest(canonical({name: digest(raw) for name, raw in domain_raw.items()})) == observed['evidence_sha256'])
        for name in DOMAIN_EXTRA:
            path = self.domain_root / (name + '.json')
            if path.exists() or path.is_symlink(): domain_raw[name] = native_cgroup.read_regular(path)
        return dict(record=copy.deepcopy(record), descriptor=binding_raw, logs=logs,
            observation=canonical(observed), domain_raw=domain_raw, workspace=copy.deepcopy(workspace), state=state,
            originals={'launch-config.json':config_raw,'launches.json':reservations_raw,
                       'stdin.txt':stdin_raw,'launch-review.json':launch_review_raw,'invocation-record.json':invocation_raw})

    def preview(self, executor, record, *, operation_id, preservation_operation_id, flow, operations):
        source = self._sources(executor, record)
        require(all(type(value) is str and ID.fullmatch(value)
                    for value in (operation_id, preservation_operation_id)))
        artifact = snapshot_file(executor.cwd, ARTIFACT, MAX_ARTIFACT)
        return dict(format='native-capture-request/1', operation_id=operation_id,
            preservation_operation_id=preservation_operation_id, invocation_id=record['invocation_id'],
            authority=copy.deepcopy(record['authority']), binding_sha256=executor.binding,
            invocation_intent_sha256=record['intent_sha256'], spec_sha256=self.binding,
            flow_sha256=fingerprint(flow), launch_operations_sha256=fingerprint(operations),
            source_receipt_sha256=digest(source['observation']), artifact_sha256=digest(artifact),
            stdout_sha256=digest(source['logs']['stdout']), stderr_sha256=digest(source['logs']['stderr']),
            domain_raw_sha256={name:digest(raw) for name,raw in source['domain_raw'].items()},
            originals_sha256={name:digest(raw) for name,raw in source['originals'].items()})

    def _preserved(self, executor, record, request, saved):
        state = executor.reservations.store.inspect()['state']
        authority = record['authority']
        workspace = state['workspaces'][authority['workspace_id']]
        original = workspace['run']['preservations'][request['preservation_operation_id']]
        require(equal(original['result'], saved) and saved['operation_id'] == request['preservation_operation_id']
                and saved['invocation_id'] == record['invocation_id'] and saved['provisional'] is True
                and saved['writer_stop_confirmed'] is False and saved['recovery_ready'] is False)
        commits = [entry for entry in state['operations'].values() if entry.get('action') == 'provider-checkpoint'
                   and equal(entry.get('result'), saved)]
        require(len(commits) == 1 and commits[0]['status'] == 'committed'
                and commits[0]['actor'] == 'trusted-local-supervisor' and commits[0]['intent'] == fingerprint(saved))
        cp = find(state['snapshot']['checkpoints'], saved['checkpoint_id'])
        require(cp['assignment_ref'] == authority['assignment_id']
                and cp['uncommitted'] == [{'location':saved['path'],'sha256':saved['manifest_sha256']}])
        path = safe_path(self.root, saved['path'])
        manifest = checkpoint.load_snapshot(path, saved['manifest_sha256'])
        context = manifest['context']
        require(context['assignment_ref'] == authority['assignment_id']
                and type(context['authority_epoch']) is int and context['authority_epoch'] == authority['epoch']
                and type(context['fencing_token']) is int and context['fencing_token'] == authority['token']
                and context['binding'] == executor.reservations.contract
                and unknown_invocation(record) in context['unknown_operations'])
        handoff.check_workspace_snapshot(self.root, workspace, manifest)
        entry = manifest['files'][ARTIFACT]
        require(type(entry['size']) is int and entry['size'] <= MAX_ARTIFACT
                and entry['sha256'] == request['artifact_sha256'])
        return state, workspace, cp, manifest, path

    def materialize(self, executor, record, *, request, flow, operations):
        """Call only AFTER the existing bootstrap has durably saved this attempt."""
        require(equal(request, self.preview(executor, record, operation_id=request['operation_id'],
            preservation_operation_id=request['preservation_operation_id'], flow=flow, operations=operations)))
        destination = self.export_root / ('capture-' + fingerprint(request['operation_id']))
        mkdir_new(destination)  # Partial directories are never adopted or overwritten.
        write_new(destination / 'intent.json', canonical(request))
        source = self._sources(executor, record)
        self._bind_source(request,source)
        saved = preserve_invocation(executor, record['invocation_id'],
            operation_id=request['preservation_operation_id'], completed=[],
            remaining=['Independent writer/external-effect reconciliation, checker and engineering acceptance remain pending'],
            evidence_refs=['native-source-observation-sha256:' + request['source_receipt_sha256'],
                           'native-stdout-sha256:' + request['stdout_sha256'],
                           'native-stderr-sha256:' + request['stderr_sha256']])
        state, workspace, cp, manifest, snapshot = self._preserved(executor, record, request, saved)
        artifact = snapshot_file(snapshot / 'data', ARTIFACT, MAX_ARTIFACT)
        require(digest(artifact) == request['artifact_sha256'])
        checkpoint_raw = snapshot_file(snapshot, 'manifest.json', checkpoint.MAX_MANIFEST)
        input_files = {'subject/expense_summary.py':artifact, 'acceptance-cases.json':self.oracle,
            'source-receipt.json':source['observation'], 'domain-review.json':self.review,
            'checkpoint.json':checkpoint_raw, 'checkpoint-record.json':canonical(cp), 'binding.json':source['descriptor']}
        source_version=checkpoint.strict_json(source['observation'])['format']
        require(source_version in ('native-cgroup-observation/1','native-cgroup-observation/2'))
        input_manifest = dict(format='expense-check-input/'+source_version.rsplit('/',1)[1],profile=PROFILE,
            run_id='capture-' + fingerprint(request['operation_id']), operation_id=request['operation_id'],
            invocation_id=record['invocation_id'],assignment_id=record['authority']['assignment_id'],
            workspace_id=record['authority']['workspace_id'],checkpoint_id=cp['id'],
            checkpoint_sha256=digest(checkpoint_raw),checkpoint_record_sha256=digest(input_files['checkpoint-record.json']),
            binding_sha256=digest(source['descriptor']),artifact_sha256=digest(artifact),oracle_sha256=ORACLE_SHA256,
            source_receipt_sha256=digest(source['observation']),
            domain_evidence_sha256=checkpoint.strict_json(source['observation'])['evidence_sha256'],
            invocation_intent_sha256=record['intent_sha256'],domain_review_sha256=digest(self.review),
            python_sha256=PYTHON_SHA,bwrap_sha256=BWRAP_SHA)
        input_files['expense-check.json'] = canonical(input_manifest)
        require(set(input_files) == INPUT_NAMES)
        require(all(len(raw)<=1048576 for raw in input_files.values()))
        mkdir_new(destination / 'inputs'); mkdir_new(destination / 'inputs/subject')
        for name, raw in input_files.items(): write_new(destination / 'inputs' / name, raw)
        mkdir_new(destination / 'provenance'); mkdir_new(destination / 'provenance/domain')
        mkdir_new(destination / 'provenance/checkpoint'); mkdir_new(destination / 'provenance/checkpoint/data')
        for name in manifest['directories']:
            mkdir_new(destination / 'provenance/checkpoint/data' / checkpoint.relative(name))
        inventory = {'intent.json': digest(canonical(request))}
        inventory.update({'inputs/' + name:digest(raw) for name, raw in input_files.items()})
        raw_provenance = {'flow.json':canonical(flow),'launch-operations.json':canonical(operations),
            'invocation.json':canonical(record),'preservation.json':canonical(saved),
            'preservation-commit.json':canonical(next(entry for entry in state['operations'].values()
                if entry.get('action') == 'provider-checkpoint' and equal(entry.get('result'),saved))),
            'stdout.log':source['logs']['stdout'],'stderr.log':source['logs']['stderr'],
            'checkpoint/manifest.json':checkpoint_raw}
        # Original Store receipts, not only the browser chain's receipt hashes.
        for row in operations[:2]:
            receipt = state['operations'][row['request']['operation_id']]
            require(row['observed'] is True and fingerprint(receipt)==row['receipt_sha256'])
            raw_provenance[row['step']+'-receipt.json'] = canonical(receipt)
        raw_provenance.update(source['originals'])
        raw_provenance.update({'domain/'+name+'.json':raw for name,raw in source['domain_raw'].items()})
        for name, entry in manifest['files'].items():
            raw = snapshot_file(snapshot / 'data', name, checkpoint.MAX_FILE)
            require(len(raw) == entry['size'] and digest(raw) == entry['sha256'])
            relative = 'provenance/checkpoint/data/' + name
            write_new(destination / relative, raw, executable=entry['mode']=='100755')
            inventory[relative] = digest(raw)
        for name, raw in raw_provenance.items():
            write_new(destination / 'provenance' / name, raw)
            inventory['provenance/' + name] = digest(raw)
        checkpoint.load_snapshot(destination / 'provenance/checkpoint', saved['manifest_sha256'])
        # Re-read the source checkpoint, relevant original Store receipt and
        # live workspace; changes are errors, not justification to rewrite.
        self._preserved(executor, record, request, saved)
        reread = self._sources(executor, record)
        require(reread['observation'] == source['observation'] and reread['domain_raw'] == source['domain_raw']
                and reread['logs'] == source['logs'] and reread['descriptor'] == source['descriptor']
                and reread['originals'] == source['originals'])
        inventory_raw = canonical(dict(format='native-capture-files/1',sha256=inventory))
        write_new(destination / 'files.json', inventory_raw)
        result = dict(format='native-checker-inputs/1',operation_id=request['operation_id'],
            relative_path=destination.name,files_sha256=digest(inventory_raw),
            input_manifest_sha256=digest(input_files['expense-check.json']),
            checkpoint_id=cp['id'],checkpoint_manifest_sha256=saved['manifest_sha256'],
            artifact_sha256=digest(artifact),preservation=saved,
            provisional=True,writer_stop_confirmed=False,checker_executed=False,
            recovery_authorized=False,submitted=False,engineering_accepted=False)
        write_new(destination / 'result.json', canonical(result))
        return result

    @staticmethod
    def _bind_source(request,source):
        require(digest(source['observation'])==request['source_receipt_sha256']
            and digest(source['descriptor'])==request['binding_sha256']
            and digest(source['logs']['stdout'])==request['stdout_sha256']
            and digest(source['logs']['stderr'])==request['stderr_sha256']
            and {key:digest(raw) for key,raw in source['domain_raw'].items()}==request['domain_raw_sha256']
            and {key:digest(raw) for key,raw in source['originals'].items()}==request['originals_sha256'])

    def replay(self, *, request, result):
        """Verify retained bytes only; never preserve again or finish partial work."""
        require(result['relative_path'] == 'capture-' + fingerprint(request['operation_id'])
                and result['operation_id'] == request['operation_id'] and request['spec_sha256'] == self.binding)
        root = no_links(self.export_root / result['relative_path'], directory=True)
        require(read_file(root / 'intent.json') == canonical(request)
                and read_file(root / 'result.json') == canonical(result))
        files_raw = read_file(root / 'files.json', limit=checkpoint.MAX_MANIFEST)
        require(digest(files_raw) == result['files_sha256'])
        files = checkpoint.strict_json(files_raw)
        require(type(files) is dict and set(files) == {'format','sha256'} and files['format']=='native-capture-files/1')
        expected = set(files['sha256']) | {'files.json','result.json'}
        actual = set()
        for path in root.rglob('*'):
            require(not path.is_symlink() and (path.is_file() or path.is_dir()))
            if path.is_file(): actual.add(path.relative_to(root).as_posix())
        require(actual == expected)
        for name, pin in files['sha256'].items():
            checkpoint.relative(name)
            require(digest(snapshot_file(root, name, checkpoint.MAX_FILE)) == pin)
        checkpoint.load_snapshot(root / 'provenance/checkpoint', result['checkpoint_manifest_sha256'])
        require(digest(read_file(root / 'inputs/expense-check.json')) == result['input_manifest_sha256'])
        return copy.deepcopy(result)
