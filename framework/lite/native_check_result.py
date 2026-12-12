"""Read one protected fixed-checker result against its original capture.

The trusted caller supplies the existing capture bridge, a fixed protected output
copy and the externally retained result-byte hash. Those inputs bind bytes; they
do not authenticate a recorder, admit an OS boundary or prove all writers stopped.
Never expose this constructor or its paths/pins as a browser route. The checker
and its candidate must already have stopped under the separately reviewed domain.

No execution, callback, Store write, retry, signature or engineering acceptance.
Complete business failure remains failed. Missing/unknown/inconsistent evidence
raises without altering any original file. The original six-case oracle and
expense_checker.case_result are reused, not a second acceptance policy.
"""
import copy
import math
import os
from pathlib import Path
import stat

from framework.lite.native_capture import (
    NativeCaptureBridge, INPUT_NAMES, private_directory, validate_observation,
)
from framework.quality import expense_checker as checker
from framework.quality import expense_checker_launcher as launcher
from framework.quality import expense_checker_single as single
from framework.local.storage import fingerprint

LOGICAL_OUTPUT = Path('/output/expense-check')
MAX_TOTAL = 40 * checker.LIMIT
PROCESS_FIELDS = {
    'exit_code', 'eof', 'reaped', 'stop_reason', 'whole_domain_stop',
    'duration_seconds', 'attempted_at_ns', 'finished_at_ns', 'supervisor_pid',
    'launch_attempted', 'output_limit_exceeded', 'timed_out', 'cleanup_errors',
}


def require(value):
    if not value:
        raise ValueError('original fixed checker evidence is incomplete or changed')


def same(left, right):
    return checker.encoded(left) == checker.encoded(right)


def identity(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_nlink)


class _Reads:
    """One bounded stable read set; no filesystem mutations."""
    def __init__(self):
        self.files = {}
        self.directories = {}
        self.total = 0
        self.max_files = 80

    def directory(self, path, names):
        before = checker.directory(path)
        actual = set()
        with os.scandir(path) as entries:
            for entry in entries:
                actual.add(entry.name)
                require(len(actual) <= len(names))
        require(actual == set(names) and checker.directory(path) == before)
        value = (before, frozenset(names))
        require(path not in self.directories or self.directories[path] == value)
        self.directories[path] = value

    def read(self, path, limit=checker.LIMIT):
        # checker.read opens with NONBLOCK/NOFOLLOW and checks regularity, links,
        # bound and before/after file and ancestor-directory identities.
        raw = checker.read(path, limit)
        current = identity(path)
        if path in self.files:
            require(self.files[path] == (raw, current, limit))
        else:
            self.total += len(raw)
            require(self.total <= MAX_TOTAL and len(self.files) < self.max_files)
            self.files[path] = (raw, current, limit)
        return raw

    def finish(self):
        for path, (raw, before, limit) in self.files.items():
            require(identity(path) == before and checker.read(path, limit) == raw
                    and identity(path) == before)
        for path, (before, names) in list(self.directories.items()):
            require(checker.directory(path) == before)
            self.directory(path, names)


class NativeCheckResultReader:
    def __init__(self, *, capture_bridge, output_root):
        require(type(capture_bridge) is NativeCaptureBridge)
        self.bridge = capture_bridge
        self.output = private_directory(output_root)
        for protected in (capture_bridge.root, capture_bridge.export_root, capture_bridge.domain_root):
            require(self.output != protected and self.output not in protected.parents
                    and protected not in self.output.parents)
        self.output_identity = checker.directory(self.output)
        self.spec = dict(format='native-check-result-spec/1', output_root=str(self.output),
                         capture_binding=capture_bridge.binding, capture_spec=copy.deepcopy(capture_bridge.spec))
        self.binding = fingerprint(self.spec)

    def _inputs(self, reads, request, result):
        observation = dict(format='native-checker-capture/1', spec=self.bridge.spec,
                           attempt=request, result=result)
        validate_observation(observation)
        require(same(self.bridge.replay(request=request, result=result), result))
        root = self.bridge.export_root / result['relative_path'] / 'inputs'
        reads.directory(root, {'subject'} | (INPUT_NAMES - {'subject/expense_summary.py'}))
        reads.directory(root / 'subject', {'expense_summary.py'})
        files = {name: reads.read(root / name) for name in sorted(INPUT_NAMES)}
        require(checker.digest(files['expense-check.json']) == result['input_manifest_sha256'])
        manifest = checker.parsed(files['expense-check.json'])
        observed = checker.parsed(files['source-receipt.json'])
        require(observed.get('format') in ('native-cgroup-observation/1','native-cgroup-observation/2'))
        expected = dict(format='expense-check-input/'+observed['format'].rsplit('/',1)[1], profile='ubuntu-expense-summary/1',
            run_id=result['relative_path'], operation_id=request['operation_id'],
            invocation_id=request['invocation_id'], assignment_id=request['authority']['assignment_id'],
            workspace_id=request['authority']['workspace_id'], checkpoint_id=result['checkpoint_id'],
            checkpoint_sha256=result['checkpoint_manifest_sha256'],
            checkpoint_record_sha256=checker.digest(files['checkpoint-record.json']),
            binding_sha256=request['binding_sha256'], artifact_sha256=result['artifact_sha256'],
            oracle_sha256=checker.ORACLE_SHA, source_receipt_sha256=request['source_receipt_sha256'],
            domain_evidence_sha256=observed['evidence_sha256'],
            invocation_intent_sha256=request['invocation_intent_sha256'],
            domain_review_sha256=self.bridge.spec['checker_domain_review_sha256'],
            python_sha256=checker.PYTHON_SHA, bwrap_sha256=checker.BWRAP_SHA)
        require(same(manifest, expected))
        pins = {'subject/expense_summary.py': 'artifact_sha256', 'acceptance-cases.json': 'oracle_sha256',
                'source-receipt.json': 'source_receipt_sha256', 'domain-review.json': 'domain_review_sha256',
                'checkpoint.json': 'checkpoint_sha256', 'checkpoint-record.json': 'checkpoint_record_sha256',
                'binding.json': 'binding_sha256'}
        require(all(checker.digest(files[name]) == manifest[key] for name, key in pins.items()))
        require(files['acceptance-cases.json'] == self.bridge.oracle and files['domain-review.json'] == self.bridge.review
                and len(files['subject/expense_summary.py']) <= 65536)
        oracle = checker.parsed(files['acceptance-cases.json'])
        require(oracle['format'] == 'fixed-cli-smoke-cases/1'
                and tuple(c['id'] for c in oracle['cases']) == checker.IDS)
        return manifest, oracle['cases']

    @staticmethod
    def _process(value):
        require(type(value) is dict and set(value) == PROCESS_FIELDS)
        require(type(value['exit_code']) is int and 0 <= value['exit_code'] < 126
                and value['eof'] is True and value['reaped'] is True
                and value['launch_attempted'] is True and value['output_limit_exceeded'] is False
                and value['timed_out'] is False and value['stop_reason'] is None
                and value['cleanup_errors'] == [] and value['whole_domain_stop'] == 'not_asserted')
        require(type(value['supervisor_pid']) is int and value['supervisor_pid'] > 1
                and type(value['attempted_at_ns']) is int and value['attempted_at_ns'] > 0
                and type(value['finished_at_ns']) is int
                and value['finished_at_ns'] >= value['attempted_at_ns']
                and type(value['duration_seconds']) in (int, float)
                and math.isfinite(value['duration_seconds']) and value['duration_seconds'] >= 0)

    def read(self, *, capture_request, capture_result, expected_result_sha256):
        """Observe exact protected bytes, never infer permission from a hash."""
        require(type(expected_result_sha256) is str and checker.HASH.fullmatch(expected_result_sha256))
        require(fingerprint(self.spec) == self.binding and self.spec['output_root'] == str(self.output)
                and self.spec['capture_binding'] == self.bridge.binding
                and same(self.spec['capture_spec'], self.bridge.spec)
                and fingerprint(self.bridge.spec) == self.bridge.binding)
        require(checker.INPUT == Path('/input') and checker.OUTPUT == LOGICAL_OUTPUT
                and checker.directory(self.output) == self.output_identity)
        request, result = copy.deepcopy(capture_request), copy.deepcopy(capture_result)
        reads = _Reads()
        manifest, oracle = self._inputs(reads, request, result)
        reads.directory(self.output, {'intent.json', 'result.json', *checker.IDS})
        report_raw = reads.read(self.output / 'result.json')
        require(checker.digest(report_raw) == expected_result_sha256)
        report = checker.parsed(report_raw)
        require(type(report) is dict and report.get('format') in ('expense-check-result/1','expense-check-result/2','expense-check-result/3'))
        version=report['format'].rsplit('/',1)[1]
        registration={}
        if version in ('2','3'):
            reads.max_files=126 if version=='3' else 96  # Six original domain/gate receipts plus fixed registration/source bytes.
            config_raw=reads.read(launcher.CONFIG)
            pin=checker.digest(config_raw);config=checker.parsed(config_raw)
            require(report.get('registration_sha256')==pin and type(config) is dict
                and set(config)=={'format','operation_id','capture_relative_path','capture_request_sha256','capture_result_sha256',
                    'capture_files_sha256','input_manifest_sha256','inputs_sha256','checker_sha256','launcher_sha256',
                    'single_sha256','review_sha256','created_at','expires_at'}
                and config['format']=='protected-expense-launch/'+version
                and config['operation_id']==request['operation_id'] and config['capture_relative_path']==result['relative_path']
                and config['input_manifest_sha256']==result['input_manifest_sha256']
                and 0<launcher.timestamp(config['expires_at'])-launcher.timestamp(config['created_at'])<=180
                and type(config['inputs_sha256']) is dict and set(config['inputs_sha256'])==INPUT_NAMES
                and all(type(v) is str and checker.HASH.fullmatch(v) for k,v in config.items()
                        if k.endswith('_sha256') and k!='inputs_sha256'))
            original=self.bridge.export_root/result['relative_path']
            for name,key in [('intent.json','capture_request_sha256'),('result.json','capture_result_sha256'),('files.json','capture_files_sha256')]:
                require(checker.digest(reads.read(original/name,4*checker.LIMIT))==config[key])
            for name in sorted(INPUT_NAMES):
                require(checker.digest(reads.read(original/'inputs'/name))==config['inputs_sha256'][name])
            for path,key in [(launcher.LAUNCHER,'launcher_sha256'),(launcher.CHECKER,'checker_sha256'),
                             (launcher.SINGLE,'single_sha256'),(launcher.REVIEW,'review_sha256')]:
                require(checker.digest(reads.read(path))==config[key])
            require(config['review_sha256']==checker.digest(self.bridge.review))
            registration={'registration_sha256':pin}
        intent = checker.parsed(reads.read(self.output / 'intent.json'))
        require(same(intent, dict(format='expense-check-intent/'+version, manifest_sha256=result['input_manifest_sha256'],
                                 original=manifest, cases=list(checker.IDS), state='attempted',**registration)))
        rows = []
        previous_finished = 0
        for case in oracle:
            root = self.output / case['id']
            names = {'input.csv', 'intent.json', 'stdout', 'stderr', 'bwrap-status', 'terminal.json', 'work'}
            if version in ('2','3'):names|={'domain.json','namespace-observed.json','release-intent.json'}
            if version=='3':names|=set(single.GUARD_FILES)
            has_output = os.path.lexists(root / 'work/output.json')
            if has_output:
                names.add('output.raw')
            reads.directory(root, names)
            reads.directory(root / 'work', {'output.json'} if has_output else set())
            csv = reads.read(root / 'input.csv')
            require(csv == case['csv'].encode())
            case_intent = checker.parsed(reads.read(root / 'intent.json'))
            argv = case_intent.get('argv') if type(case_intent) is dict else None
            require(type(argv) is list and len(argv) > 2 and type(argv[2]) is str
                    and argv[2].isascii() and argv[2].isdecimal() and 0 < int(argv[2]) <= 1048576)
            if version=='1':
                require(same(case_intent, dict(operation_id=manifest['operation_id'] + ':' + case['id'],
                    argv=checker.command(LOGICAL_OUTPUT / case['id'], int(argv[2])),
                    input_sha256=checker.digest(csv), state='attempted')))
            else:
                require(len(argv)>4 and type(argv[4]) is str and argv[4].isascii() and argv[4].isdecimal())
                require(same(case_intent,dict(format='expense-case-intent/'+version,
                    operation_id=manifest['operation_id']+':'+case['id'],registration_sha256=pin,
                    argv=single.command(launcher.CAPTURES/config['capture_relative_path']/'inputs',
                        launcher.OUTPUT/'expense-check'/case['id'],int(argv[4]),int(argv[2]),
                        result['artifact_sha256'],checker.digest(csv),launcher.LAUNCHER,config['expires_at']),
                    input_sha256=checker.digest(csv),state='attempted')))
            stdout, stderr = reads.read(root / 'stdout'), reads.read(root / 'stderr')
            status = reads.read(root / 'bwrap-status', 16384)
            domain_binding={}
            if version in ('2','3'):
                domain_raw=reads.read(root/'domain.json');domain=checker.parsed(domain_raw)
                single.validate_domain(domain,reads.read(root/'namespace-observed.json'),reads.read(root/'release-intent.json'),
                    {'stdout':stdout,'stderr':stderr,'status':status},pin=pin,
                    operation_id=manifest['operation_id']+':'+case['id'],case_id=case['id'],
                    release_frame=launcher.RELEASE,parse=checker.parsed,expected_version=version,
                    guardian_records={name:reads.read(root/name,16384) for name in single.GUARD_FILES} if version=='3' else None,
                    expires_at=config['expires_at'] if version=='3' else None)
                domain_binding={'domain_sha256':checker.digest(domain_raw)}
            output = reads.read(root / 'output.raw') if has_output else None
            if has_output:
                require(reads.read(root / 'work/output.json') == output)
            terminal = checker.parsed(reads.read(root / 'terminal.json'))
            require(type(terminal) is dict and type(terminal.get('process')) is dict)
            process = terminal['process']
            self._process(process)
            require(process['attempted_at_ns'] >= previous_finished)
            previous_finished = process['finished_at_ns']
            outcome = checker.case_result(case, process, stderr, output, status)
            require(outcome in ('passed', 'failed'))
            row = dict(case_id=case['id'], status=outcome, process=process,
                stdout_sha256=checker.digest(stdout), stderr_sha256=checker.digest(stderr),
                bwrap_status_sha256=checker.digest(status), stdout_size=len(stdout), stderr_size=len(stderr),
                output_sha256=checker.digest(output) if output is not None else None,**domain_binding)
            require(same(terminal, row))
            rows.append(row)
        passed = sum(row['status'] == 'passed' for row in rows)
        require(same(report, dict(format='expense-check-result/'+version, manifest_sha256=result['input_manifest_sha256'],
            original=manifest, cases=rows, total=6, passed=passed, status='observed',
            engineering_accepted=False, source_stop_verified=False, checker_domain_admission='not_asserted',**registration)))
        reads.finish()
        require(same(self.bridge.replay(request=request, result=result), result)
                and checker.directory(self.output) == self.output_identity)
        # Recheck after replay's longer checkpoint scans too; no continuous seal
        # is claimed. The protected original recorder/caller supplies that duty.
        reads.finish()
        return dict(format='native-check-result/1', capture_operation_id=request['operation_id'],
            invocation_id=request['invocation_id'], input_manifest_sha256=result['input_manifest_sha256'],
            result_sha256=expected_result_sha256, artifact_sha256=result['artifact_sha256'],
            checkpoint_id=result['checkpoint_id'], status='passed' if passed == 6 else 'failed',
            passed=passed, total=6, cases=copy.deepcopy(rows),
            output_files_sha256={path.relative_to(self.output).as_posix(): checker.digest(raw)
                for path, (raw, _, _) in reads.files.items() if path.is_relative_to(self.output)},
            source_stop_verified=False, execution_admitted=False, engineering_accepted=False)
