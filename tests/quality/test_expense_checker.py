"""Prepared only. Owned files + explicit fake bwrap observations, NOT OS admission.

No real candidate program, bwrap, namespace, native cgroup or provider is run by
these unit cases. The actual fixed Popen producer needs separate exact-domain
validation; six oracle values were retained independently from baseline bytes.
"""
import copy
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
from contextlib import contextmanager
import unittest
from unittest import mock

from framework.quality import expense_checker as checker
from framework.adapters.invocation import ProcessExecutor, LaunchReservations

ORACLE = Path(__file__).with_name('fixtures') / 'expense-cases.json'


class ExpenseCheckerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.input = self.root / 'input'
        self.input.mkdir()
        (self.input / 'subject').mkdir()
        self.output = self.root / 'output'
        self.output.mkdir()
        self.patch = mock.patch.multiple(checker, INPUT=self.input,
                                         OUTPUT=self.output / 'expense-check')
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.oracle_raw = ORACLE.read_bytes()
        self.oracle = json.loads(self.oracle_raw)['cases']
        self.original = {
            'subject/expense_summary.py': b'# synthetic sealed fixture, never executed\n',
            'acceptance-cases.json': self.oracle_raw,
            'domain-review.json': b'{"scope":"unit fixture, NOT admission"}\n',
        }
        # Actual ProcessExecutor constructor performs pin/namespace checks but
        # never launches. The export below is its real six-field fingerprint,
        # not an unrelated arbitrary JSON fixture standing in for a binding.
        workspace = self.root / 'project/.ai-org/workspaces/workspace-1'
        workspace.mkdir(parents=True)
        reservations = self.root / 'reservations'
        reservations.mkdir()
        journal = self.root / 'journal'
        journal.mkdir()
        executable = self.root / 'never-executed-wrapper'
        executable.write_bytes(b'# owned fixture; never executed\n')
        executor = ProcessExecutor(selection={'agent_tool': 'codex'}, argv=[str(executable)],
            cwd=workspace, environment={'PATH': '/usr/bin:/bin'}, journal_root=journal,
            pinned_files={str(executable): checker.digest(executable.read_bytes())},
            authorize=lambda *args: False, launch_reservations=LaunchReservations(reservations))
        self.descriptor = dict(argv=list(executor.argv), cwd=str(executor.cwd),
            environment=executor.environment, pins=executor.pins, selection=executor.selection,
            launch_domain=executor.launch_domain)
        self.original['binding.json'] = json.dumps(self.descriptor, sort_keys=True,
            separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()
        self.assertEqual(executor.binding, checker.digest(self.original['binding.json']))
        self.original['checkpoint.json'] = checker.encoded(dict(format='recovery-checkpoint/1',
            context=dict(assignment_ref='assignment-1', authority_epoch=1, fencing_token=2),
            files={'expense_summary.py': dict(sha256=checker.digest(self.original['subject/expense_summary.py']),
                                            size=len(self.original['subject/expense_summary.py']))}))
        self.original['checkpoint-record.json'] = checker.encoded(dict(id='checkpoint-1',
            assignment_ref='assignment-1', uncommitted=[dict(location='.ai-org/checkpoints/checkpoint-1',
            sha256=checker.digest(self.original['checkpoint.json']))]))
        self.observed = dict(format='native-cgroup-observation/1', registration=dict(
            invocation_id='invocation-1', workspace=str(workspace), binding_sha256=checker.digest(self.original['binding.json']),
            intent_sha256='a' * 64, authority=dict(assignment_id='assignment-1', workspace_id='workspace-1', epoch=1, token=2)),
            evidence_sha256='e' * 64, original_domain_empty=True, original_domain_removed=True,
            writer_stop_confirmed=False, external_effects='unverified', execution_admitted=False)
        self.original['source-receipt.json'] = checker.encoded(self.observed)
        self.manifest = dict(format='expense-check-input/1', profile='ubuntu-expense-summary/1',
             run_id='run-1', operation_id='check-1', invocation_id='invocation-1',
             assignment_id='assignment-1', workspace_id='workspace-1', checkpoint_id='checkpoint-1',
             checkpoint_sha256=checker.digest(self.original['checkpoint.json']),
             checkpoint_record_sha256=checker.digest(self.original['checkpoint-record.json']),
             binding_sha256=checker.digest(self.original['binding.json']),
             artifact_sha256=checker.digest(self.original['subject/expense_summary.py']),
             oracle_sha256=checker.ORACLE_SHA, source_receipt_sha256=checker.digest(self.original['source-receipt.json']),
             domain_evidence_sha256='e' * 64, invocation_intent_sha256='a' * 64,
             domain_review_sha256=checker.digest(self.original['domain-review.json']),
             python_sha256=checker.PYTHON_SHA, bwrap_sha256=checker.BWRAP_SHA)
        for name, raw in self.original.items():
            (self.input / name).write_bytes(raw)
        self.pin = self.publish()

    def publish(self):
        raw = checker.encoded(self.manifest)
        (self.input / 'expense-check.json').write_bytes(raw)
        return checker.digest(raw)

    @staticmethod
    def process(code=0):
        return dict(exit_code=code, stop_reason=None, reaped=True, eof=True,
                    whole_domain_stop='not_asserted', duration_seconds=.01)

    @staticmethod
    def status(code=0):
        return checker.encoded({'child-pid': 123}) + checker.encoded({'exit-code': code})

    def fake_capture(self, root, operation_id, input_sha256):
        # Actual journal writer runs; only the process transport is synthetic.
        checker.save(root / 'intent.json', checker.encoded(dict(
            operation_id=operation_id, input_sha256=input_sha256, state='attempted',
            argv=checker.command(root, 9))))
        case = next(c for c in self.oracle if c['id'] == root.name)
        code = 0 if case['exit'] == 0 else 1
        if 'expected' in case:
            (root / 'work/output.json').write_bytes(checker.encoded(case['expected']))
        return self.process(code), b'', b'fixed validation failure\n' if code else b'', self.status(code)

    def run_fake(self, capture=None):
        original_read = checker.read
        def fake_binary(path, limit=checker.LIMIT):
            if path == checker.BWRAP:
                return b'fixture bwrap'
            if path == checker.PYTHON:
                return b'fixture python'
            return original_read(path, limit)
        # Only binary pins are replaced with fixture hashes; raw oracle stays exact.
        self.manifest['bwrap_sha256'] = checker.digest(b'fixture bwrap')
        self.manifest['python_sha256'] = checker.digest(b'fixture python')
        pin = self.publish()
        with mock.patch.multiple(checker, BWRAP_SHA=self.manifest['bwrap_sha256'],
                                 PYTHON_SHA=self.manifest['python_sha256']), \
             mock.patch.object(checker, 'read', side_effect=fake_binary), \
             mock.patch.object(checker.sys, 'platform', 'linux'), \
             mock.patch.object(checker.os, 'geteuid', return_value=65534), \
             mock.patch.object(checker, 'capture', side_effect=capture or self.fake_capture), \
             mock.patch.object(checker.subprocess, 'Popen', side_effect=AssertionError('no actual process')):
            return checker.run(pin)

    def test_exact_original_oracle_and_binding(self):
        self.assertEqual(checker.digest(self.oracle_raw), checker.ORACLE_SHA)
        manifest, files, cases = checker.load_manifest(self.pin)
        self.assertEqual(tuple(c['id'] for c in cases), checker.IDS)
        self.assertEqual(files['acceptance-cases.json'], self.oracle_raw)
        self.assertEqual(manifest['artifact_sha256'], checker.digest(self.original['subject/expense_summary.py']))

    def test_wrong_manifest_pin_and_unrequested_field(self):
        with self.assertRaises(ValueError):
            checker.load_manifest('0' * 64)
        self.manifest['argv'] = ['/bin/sh']
        with self.assertRaises(ValueError):
            checker.load_manifest(self.publish())

    def test_original_observation_identity_and_self_admission_rejected(self):
        for path, value in [('invocation_id', 'different'), ('binding_sha256', '0' * 64)]:
            changed = copy.deepcopy(self.observed)
            changed['registration'][path] = value
            raw = checker.encoded(changed)
            (self.input / 'source-receipt.json').write_bytes(raw)
            self.manifest['source_receipt_sha256'] = checker.digest(raw)
            with self.assertRaises(ValueError):
                checker.load_manifest(self.publish())
        changed = copy.deepcopy(self.observed)
        changed['execution_admitted'] = True
        raw = checker.encoded(changed)
        (self.input / 'source-receipt.json').write_bytes(raw)
        self.manifest['source_receipt_sha256'] = checker.digest(raw)
        with self.assertRaises(ValueError):
            checker.load_manifest(self.publish())

    def test_changed_oracle_artifact_checkpoint_fail_closed(self):
        for name in ('acceptance-cases.json', 'subject/expense_summary.py', 'checkpoint.json'):
            path = self.input / name
            original = path.read_bytes()
            path.write_bytes(original + b' ')
            with self.assertRaises(ValueError):
                checker.load_manifest(self.pin)
            path.write_bytes(original)

    def test_links_hardlinks_and_parent_escape_rejected(self):
        path = self.input / 'subject/expense_summary.py'
        path.unlink()
        actual = self.root / 'elsewhere'
        actual.write_bytes(self.original['subject/expense_summary.py'])
        path.symlink_to(actual)
        with self.assertRaises(OSError):
            checker.load_manifest(self.pin)
        path.unlink()
        os.link(actual, path)
        with self.assertRaises(ValueError):
            checker.load_manifest(self.pin)
        path.unlink()
        (self.input / 'subject').rmdir()
        (self.input / 'subject').symlink_to(self.root)
        with self.assertRaises(ValueError):
            checker.load_manifest(self.pin)

    def test_fixed_command_hides_oracle_control_other_cases(self):
        argv = checker.command(self.output / 'ordinary_and_negative', 9)
        self.assertEqual(argv[:3], [str(checker.BWRAP), '--json-status-fd', '9'])
        self.assertNotIn('--unshare-all', argv)
        for namespace in ('user', 'pid', 'net', 'ipc', 'uts', 'cgroup'):
            self.assertIn('--unshare-' + namespace, argv)
            self.assertNotIn('--unshare-' + namespace + '-try', argv)
        self.assertIn('--die-with-parent', argv)
        self.assertNotIn('--as-pid-1', argv)
        self.assertEqual(argv[-8:], ['/usr/bin/python3.14', '-I', '-B', '-S',
                         '/case/expense_summary.py', '/case/input.csv', '--output', '/work/output.json'])
        self.assertNotIn(str(self.input), argv)
        self.assertNotIn(str(self.output), argv)
        self.assertFalse(any('acceptance-cases' in word or 'receipt' in word for word in argv))

    def test_independent_positive_and_wrong_output(self):
        case = self.oracle[0]
        self.assertEqual(checker.case_result(case, self.process(), b'', checker.encoded(case['expected']), self.status()), 'passed')
        wrong = {'totals': {'food': '14.30'}, 'grand_total': '14.30'}
        self.assertEqual(checker.case_result(case, self.process(), b'', checker.encoded(wrong), self.status()), 'failed')

    def test_decimal_chinese_crlf_and_empty_have_distinct_expected(self):
        for case in self.oracle[1:4]:
            self.assertEqual(checker.case_result(case, self.process(), b'', checker.encoded(case['expected']), self.status()), 'passed')
            self.assertEqual(checker.case_result(case, self.process(), b'', b'{}', self.status()), 'failed')

    def test_invalid_input_requires_unchanged_or_absent_output_and_stderr(self):
        preserve, absent = self.oracle[4:]
        for case, output in [(preserve, preserve['preexisting_output'].encode()), (absent, None)]:
            self.assertEqual(checker.case_result(case, self.process(1), b'invalid', output, self.status(1)), 'passed')
            self.assertEqual(checker.case_result(case, self.process(1), b'', output, self.status(1)), 'failed')
            self.assertEqual(checker.case_result(case, self.process(1), b'invalid', b'overwritten', self.status(1)), 'failed')

    def test_tool_failure_cannot_pass_negative_case(self):
        for status in (b'', b'{"child-pid":123}\n', b'{"exit-code":1}\n',
                       self.status(0), self.status(1) + b'{}\n'):
            self.assertEqual(checker.case_result(self.oracle[5], self.process(1), b'failure', None, status), 'unverifiable')
        for code in (-9, 126, 127, 137):
            self.assertEqual(checker.case_result(self.oracle[5], self.process(code), b'failure', None, self.status(code)), 'unverifiable')

    def test_timeout_unknown_or_missing_eof_is_unverifiable(self):
        for field, value in [('stop_reason', 'TimeoutError'), ('reaped', False), ('eof', False)]:
            observation = self.process(1)
            observation[field] = value
            self.assertEqual(checker.case_result(self.oracle[5], observation, b'error', None, self.status(1)), 'unverifiable')

    def test_duplicate_nonfinite_and_bool_status_rejected(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}'):
            with self.assertRaises(ValueError):
                checker.parsed(raw)
        self.assertFalse(checker.launch_status(b'{"child-pid":true}\n{"exit-code":0}\n', 0))
        self.assertFalse(checker.launch_status(b'{"child-pid":2}\n{"exit-code":false}\n', 0))

    def test_full_fake_transport_produces_original_six_raw_records(self):
        result = self.run_fake()
        self.assertEqual(result['passed'], 6)
        self.assertEqual(result['status'], 'observed')
        self.assertFalse(result['engineering_accepted'])
        self.assertFalse(result['source_stop_verified'])
        self.assertEqual(result['checker_domain_admission'], 'not_asserted')
        for case in self.oracle:
            root = checker.OUTPUT / case['id']
            self.assertEqual((root / 'input.csv').read_bytes(), case['csv'].encode())
            terminal = json.loads((root / 'terminal.json').read_bytes())
            self.assertEqual(terminal['stdout_sha256'], checker.digest((root / 'stdout').read_bytes()))
            self.assertEqual(terminal['bwrap_status_sha256'], checker.digest((root / 'bwrap-status').read_bytes()))
        self.assertEqual((checker.OUTPUT / 'intent.json').read_bytes()[:1], b'{')

    def test_original_operation_cannot_be_repeated(self):
        self.run_fake()
        before = (checker.OUTPUT / 'intent.json').read_bytes()
        with self.assertRaises(FileExistsError):
            self.run_fake()
        self.assertEqual((checker.OUTPUT / 'intent.json').read_bytes(), before)

    def test_output_symlink_preserves_failure_no_follow(self):
        def altered(root, operation_id, input_sha256):
            result = self.fake_capture(root, operation_id, input_sha256)
            path = root / 'work/output.json'
            path.unlink()
            path.symlink_to(self.input / 'acceptance-cases.json')
            return result
        result = self.run_fake(altered)
        self.assertEqual(result['status'], 'incomplete')
        self.assertEqual(result['cases'][0]['status'], 'unverifiable')
        self.assertFalse((checker.OUTPUT / self.oracle[0]['id'] / 'output.raw').exists())

    def test_changed_original_after_child_never_passes(self):
        def altered(root, operation_id, input_sha256):
            result = self.fake_capture(root, operation_id, input_sha256)
            (self.input / 'subject/expense_summary.py').write_bytes(b'# changed\n')
            return result
        result = self.run_fake(altered)
        self.assertEqual(result['passed'], 0)
        self.assertEqual(result['cases'][0]['status'], 'unverifiable')

    def test_exclusive_writer_does_not_clear_partial_record(self):
        path = self.output / 'partial'
        checker.save(path, b'original intent\n')
        with self.assertRaises(FileExistsError):
            checker.save(path, b'new intent\n')
        self.assertEqual(path.read_bytes(), b'original intent\n')

    def test_partial_tool_observation_stops_later_cases(self):
        def failed(root, operation_id, input_sha256):
            observed, stdout, stderr, status = self.fake_capture(root, operation_id, input_sha256)
            observed['stop_reason'] = 'TimeoutError'
            observed['eof'] = False
            return observed, stdout, stderr, status
        result = self.run_fake(failed)
        self.assertEqual(len(result['cases']), 1)
        self.assertFalse((checker.OUTPUT / self.oracle[1]['id']).exists())
        self.assertTrue((checker.OUTPUT / self.oracle[0]['id'] / 'stdout').exists())

    def test_root_artifact_and_checkpoint_original_identity_cannot_be_swapped(self):
        for mutate in ('nested', 'assignment', 'fence', 'bool_epoch', 'bool_token'):
            checkpoint = json.loads(self.original['checkpoint.json'])
            if mutate == 'nested':
                checkpoint['files']['nested/expense_summary.py'] = checkpoint['files'].pop('expense_summary.py')
            elif mutate == 'assignment':
                checkpoint['context']['assignment_ref'] = 'other-assignment'
            elif mutate == 'bool_epoch':
                checkpoint['context']['authority_epoch'] = True
            elif mutate == 'bool_token':
                checkpoint['context']['fencing_token'] = True
            else:
                checkpoint['context']['fencing_token'] = 3
            raw = checker.encoded(checkpoint)
            (self.input / 'checkpoint.json').write_bytes(raw)
            self.manifest['checkpoint_sha256'] = checker.digest(raw)
            record = json.loads(self.original['checkpoint-record.json'])
            record['uncommitted'][0]['sha256'] = checker.digest(raw)
            raw_record = checker.encoded(record)
            (self.input / 'checkpoint-record.json').write_bytes(raw_record)
            self.manifest['checkpoint_record_sha256'] = checker.digest(raw_record)
            with self.assertRaises(ValueError):
                checker.load_manifest(self.publish())

    def test_actual_capture_popen_failure_keeps_intent_without_fake_exit(self):
        root = self.output / 'capture'
        root.mkdir()
        with mock.patch.object(checker.subprocess, 'Popen', side_effect=OSError('fixed launch failure')):
            observed, stdout, stderr, status = checker.capture(root, 'original-operation', 'a' * 64)
        self.assertTrue((root / 'intent.json').exists())
        self.assertEqual(observed['stop_reason'], 'OSError')
        self.assertIsNone(observed['exit_code'])
        self.assertFalse(observed['eof'])
        self.assertFalse(observed['reaped'])
        self.assertEqual((stdout, stderr, status), (b'', b'', b''))

    def test_binding_requires_actual_canonical_executor_descriptor(self):
        self.assertEqual(self.original['binding.json'], json.dumps(self.descriptor,
            sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode())
        for raw in (self.original['binding.json'] + b'\n', b'{"original":"arbitrary"}',
                    checker.encoded(dict(self.descriptor, cwd='/different/workspace'))[:-1]):
            (self.input / 'binding.json').write_bytes(raw)
            # Even a caller repinning both files cannot turn a wrong descriptor
            # into the canonical original executor binding for this workspace.
            self.manifest['binding_sha256'] = checker.digest(raw)
            receipt = copy.deepcopy(self.observed)
            receipt['registration']['binding_sha256'] = checker.digest(raw)
            receipt_raw = checker.encoded(receipt)
            (self.input / 'source-receipt.json').write_bytes(receipt_raw)
            self.manifest['source_receipt_sha256'] = checker.digest(receipt_raw)
            with self.assertRaises(ValueError):
                checker.load_manifest(self.publish())

    @contextmanager
    def capture_faults(self, *, interrupted):
        """Fake OS transport only; real capture loop/journal/cleanup code runs.

        No daemon, Popen, signal, sleep, namespace or real child exists. Each
        interface has separate failure/observation facts, including EOF.
        """
        events = []
        raw = {700: self.status(), 702: b'already captured stdout\n',
               703: b'already captured stderr\n'}
        sent = set()
        clock = SimpleNamespace(monotonic=lambda: 1.0, time_ns=lambda: 123000000000)
        real_os = checker.os

        class Pipe:
            def __init__(self, fd, name):
                self.fd, self.name = fd, name
            def fileno(self):
                return self.fd
            def close(self):
                events.append('close-' + self.name)
                if interrupted or self.name == 'stdout':
                    raise OSError(5, 'synthetic close failure')

        class Process:
            pid = 43210
            stdout, stderr = Pipe(702, 'stdout'), Pipe(703, 'stderr')
            def wait(self, timeout):
                events.append('wait')
                if interrupted:
                    raise OSError(5, 'synthetic wait failure')
                return 0

        class Selector:
            def __init__(self):
                self.keys, self.round = {}, 0
            def register(self, fileobj, mask, name):
                fd = fileobj if type(fileobj) is int else fileobj.fileno()
                self.keys[fd] = SimpleNamespace(fd=fd, fileobj=fileobj, data=name)
            def unregister(self, fileobj):
                fd = fileobj if type(fileobj) is int else fileobj.fileno()
                del self.keys[fd]
            def get_map(self):
                return self.keys
            def select(self, timeout):
                self.round += 1
                if interrupted and self.round == 2:
                    raise OSError(5, 'synthetic collection interruption')
                return [(key, 1) for key in list(self.keys.values())]
            def close(self):
                events.append('close-selector')
                if interrupted:
                    raise OSError(5, 'synthetic selector failure')

        def read(fd, limit):
            if fd not in raw:
                return real_os.read(fd, limit)
            if fd in sent:
                return b''
            sent.add(fd)
            return raw[fd]
        def close(fd):
            if fd in (700, 701):
                events.append('close-fd-' + str(fd))
                if interrupted and fd == 700:
                    raise OSError(5, 'synthetic fd failure')
            else:
                real_os.close(fd)
        def killpg(pid, sig):
            self.assertEqual(pid, 43210)
            events.append('killpg')
            raise PermissionError(1, 'synthetic signal failure')
        def popen(argv, **kwargs):
            self.assertEqual(argv[:3], [str(checker.BWRAP), '--json-status-fd', '701'])
            self.assertEqual(kwargs['pass_fds'], (701,))
            events.append('popen')
            return Process()
        os_proxy = SimpleNamespace(**{name: getattr(real_os, name) for name in dir(real_os)})
        os_proxy.pipe = lambda: (700, 701)
        os_proxy.read, os_proxy.close, os_proxy.killpg = read, close, killpg
        os_proxy.set_blocking = lambda fd, flag: None
        subprocess_proxy = SimpleNamespace(Popen=popen, DEVNULL=checker.subprocess.DEVNULL,
            PIPE=checker.subprocess.PIPE, TimeoutExpired=checker.subprocess.TimeoutExpired)
        with mock.patch.object(checker, 'os', os_proxy), \
             mock.patch.object(checker, 'time', clock), \
             mock.patch.object(checker, 'selectors', SimpleNamespace(DefaultSelector=Selector, EVENT_READ=1)), \
             mock.patch.object(checker, 'subprocess', subprocess_proxy):
            yield events, raw

    def test_cleanup_faults_do_not_erase_captured_bytes_or_skip_other_cleanup(self):
        real_capture = checker.capture
        observed = {}
        def fault_capture(root, operation_id, input_sha256):
            with self.capture_faults(interrupted=True) as (events, raw):
                result = real_capture(root, operation_id, input_sha256)
                observed.update(events=events, raw=raw, result=result)
                return result
        result = self.run_fake(fault_capture)
        process, stdout, stderr, status = observed['result']
        self.assertEqual((stdout, stderr, status),
                         (observed['raw'][702], observed['raw'][703], observed['raw'][700]))
        self.assertFalse(process['eof'])
        self.assertFalse(process['reaped'])
        self.assertIsNone(process['exit_code'])
        steps = [row['step'] for row in process['cleanup_errors']]
        self.assertEqual(steps, ['kill-original-group', 'wait-original-child', 'close-selector',
                                'close-status-read', 'close-stdout', 'close-stderr'])
        self.assertIn('close-stderr', observed['events'])
        self.assertEqual(result['cases'][0]['status'], 'unverifiable')
        root = checker.OUTPUT / self.oracle[0]['id']
        self.assertEqual((root / 'stdout').read_bytes(), stdout)
        self.assertEqual((root / 'stderr').read_bytes(), stderr)
        self.assertEqual((root / 'bwrap-status').read_bytes(), status)
        self.assertEqual(len(result['cases']), 1)

    def test_close_failure_after_actual_fake_eof_preserves_facts_but_not_success(self):
        root = self.output / 'closed-capture'
        root.mkdir()
        with self.capture_faults(interrupted=False) as (events, raw):
            process, stdout, stderr, status = checker.capture(root, 'original-operation', 'a' * 64)
        self.assertTrue(process['eof'])  # All three fake streams returned EOF.
        self.assertTrue(process['reaped'])  # The owned fake wait returned 0.
        self.assertEqual(process['exit_code'], 0)
        self.assertEqual(process['stop_reason'], 'CleanupError')
        self.assertEqual(process['cleanup_errors'][0]['step'], 'close-stdout')
        self.assertNotIn('killpg', events)
        self.assertIn('close-stderr', events)
        self.assertEqual((stdout, stderr, status), (raw[702], raw[703], raw[700]))
        self.assertEqual(checker.case_result(self.oracle[0], process, stderr,
            checker.encoded(self.oracle[0]['expected']), status), 'unverifiable')

    def test_last_case_failed_and_unverifiable_have_distinct_completion(self):
        # Same six-case fixture and five successful preceding cases. Each
        # immutable attempt gets its own owned output directory; no replay or
        # deletion of the first attempt's raw records to run the comparison.
        for last_status, expected in [('failed', 'observed'), ('unverifiable', 'incomplete')]:
            with self.subTest(last_status=last_status), \
                 mock.patch.object(checker, 'OUTPUT', self.output / ('last-' + last_status)):
                def final_case(root, operation_id, input_sha256):
                    process, stdout, stderr, status = self.fake_capture(root, operation_id, input_sha256)
                    if root.name == self.oracle[-1]['id']:
                        if last_status == 'failed':
                            process['exit_code'] = 0  # Known wrong behavior for invalid header.
                            status = self.status(0)
                        else:
                            status = b''  # Missing trusted launch/exit evidence, not business failure.
                    return process, stdout, stderr, status
                result = self.run_fake(final_case)
                self.assertEqual([case['status'] for case in result['cases'][:5]], ['passed'] * 5)
                self.assertEqual(len(result['cases']), 6)
                self.assertEqual(result['cases'][-1]['status'], last_status)
                self.assertEqual(result['status'], expected)
                self.assertEqual((result['passed'], result['total']), (5, 6))
                self.assertFalse(result['engineering_accepted'])
                self.assertEqual(json.loads((checker.OUTPUT / 'result.json').read_bytes()), result)
                last = checker.OUTPUT / self.oracle[-1]['id']
                self.assertEqual((last / 'input.csv').read_bytes(), self.oracle[-1]['csv'].encode())
                self.assertEqual((last / 'stdout').read_bytes(), b'')
                self.assertEqual((last / 'stderr').read_bytes(), b'fixed validation failure\n')
                self.assertEqual((last / 'bwrap-status').read_bytes(),
                                 self.status(0) if last_status == 'failed' else b'')
