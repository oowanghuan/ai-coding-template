"""Prepared, NOT_RUN. Actual owned Git/Store/capture and checker file producer;
explicit fake checker transport/tool observations, never real bwrap or native CLI.
Run only inside a separately admitted exact test domain. No OS admission claims.
"""
import copy
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_native_capture as capture_fixture
from framework.lite import native_check_result as consumer
from framework.quality import expense_checker as checker


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires exact admitted fixture domain')
class NativeCheckResultTests(unittest.TestCase):
    def setUp(self):
        self.fixture = capture_fixture.NativeCaptureTests('test_actual_preservation_and_exact_eight_parser_inputs')
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        executor, record = self.fixture.finished()
        self.request, self.result = self.fixture.save(executor, record)
        self.inputs = self.fixture.exports / self.result['relative_path'] / 'inputs'
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.output = self.parent / 'expense-check'
        self.cases = checker.parsed((self.inputs / 'acceptance-cases.json').read_bytes())['cases']

    def produce(self, last='passed'):
        """Real run's journal/files, fake child bytes deliberately from oracle.

        This constructs protected synthetic observations, NOT a program passing
        its acceptance test. Original capture/manifest/independent oracle stay
        byte-for-byte unchanged. Logical argv is the real fixed checker view.
        """
        original_read, original_digest = checker.read, checker.digest
        def tool_read(path, limit=checker.LIMIT):
            if path == checker.BWRAP: return b'synthetic-bwrap-observation'
            if path == checker.PYTHON: return b'synthetic-python-observation'
            return original_read(path, limit)
        def tool_digest(raw):
            if raw == b'synthetic-bwrap-observation': return checker.BWRAP_SHA
            if raw == b'synthetic-python-observation': return checker.PYTHON_SHA
            return original_digest(raw)
        def fake_capture(root, operation_id, input_sha256):
            index = checker.IDS.index(root.name)
            case = self.cases[index]
            with patch.object(checker, 'INPUT', Path('/input')):
                argv = checker.command(consumer.LOGICAL_OUTPUT / root.name, 17)
            checker.save(root / 'intent.json', checker.encoded(dict(operation_id=operation_id,
                argv=argv, input_sha256=input_sha256, state='attempted')))
            code, stderr = (0, b'') if 'expected' in case else (1, b'invalid input\n')
            if 'expected' in case:
                checker.save(root / 'work/output.json', checker.encoded(case['expected']))
            if index == 5 and last == 'failed': stderr = b''
            process = dict(exit_code=code, eof=True, reaped=True, stop_reason=None,
                whole_domain_stop='not_asserted', duration_seconds=0.1,
                attempted_at_ns=1000 + index * 100, finished_at_ns=1050 + index * 100,
                supervisor_pid=4000 + index, launch_attempted=True,
                output_limit_exceeded=False, timed_out=False, cleanup_errors=[])
            if index == 5 and last == 'unverifiable': process['eof'] = False
            status = checker.encoded({'child-pid': 5000 + index}) + checker.encoded({'exit-code': code})
            return process, b'synthetic stdout\n', stderr, status
        os_proxy = SimpleNamespace(**{key:getattr(checker.os,key) for key in dir(checker.os)})
        os_proxy.geteuid = lambda: 65534
        with patch.object(checker, 'INPUT', self.inputs), patch.object(checker, 'OUTPUT', self.output), \
             patch.object(checker, 'read', side_effect=tool_read), patch.object(checker, 'digest', side_effect=tool_digest), \
             patch.object(checker, 'os', os_proxy), patch.object(checker, 'sys', SimpleNamespace(platform='linux')), \
             patch.object(checker, 'capture', side_effect=fake_capture), \
             patch.object(checker.subprocess, 'Popen', side_effect=AssertionError('no checker child')):
            self.produced = checker.run(self.result['input_manifest_sha256'])
        self.reader = consumer.NativeCheckResultReader(capture_bridge=self.fixture.bridge, output_root=self.output)
        self.pin = checker.digest((self.output / 'result.json').read_bytes())
        return self.produced

    def read(self, **kwargs):
        return self.reader.read(capture_request=kwargs.get('request', self.request),
            capture_result=kwargs.get('result', self.result), expected_result_sha256=kwargs.get('pin', self.pin))

    def rewrite(self, path, mutate):
        value = checker.parsed(path.read_bytes()); mutate(value)
        path.write_bytes(checker.encoded(value))

    def test_actual_capture_producer_consumer_preserves_original_state(self):
        self.produce(); before = self.fixture.state()
        value = self.read()
        self.assertEqual((value['status'], value['passed'], value['total']), ('passed', 6, 6))
        self.assertEqual(value['invocation_id'], self.request['invocation_id'])
        self.assertFalse(value['source_stop_verified']); self.assertFalse(value['execution_admitted'])
        self.assertFalse(value['engineering_accepted'])
        self.assertEqual(self.fixture.state(), before)
        self.assertEqual(self.fixture.state()['deliveries'], {})

    def test_last_determinate_business_failure_remains_failed(self):
        self.assertEqual(self.produce('failed')['status'], 'observed')
        value = self.read()
        self.assertEqual((value['status'], value['passed']), ('failed', 5))
        self.assertEqual(value['cases'][-1]['status'], 'failed')

    def test_last_unknown_is_not_six_case_completion(self):
        self.assertEqual(self.produce('unverifiable')['status'], 'incomplete')
        with self.assertRaises(ValueError): self.read()

    def test_wrong_result_pin_and_invented_pass_summary_rejected(self):
        self.produce('failed')
        with self.assertRaises(ValueError): self.read(pin='0' * 64)
        path = self.output / 'result.json'
        self.rewrite(path, lambda value: value.update(passed=6))
        with self.assertRaises(ValueError): self.read(pin=checker.digest(path.read_bytes()))

    def test_missing_extra_and_unknown_files_rejected(self):
        self.produce()
        for name in ('unknown.json', 'unexpected'):
            path = self.output / name; path.write_bytes(b'{}')
            with self.subTest(name=name), self.assertRaises(ValueError): self.read()
            path.unlink()
        path = self.output / checker.IDS[-1] / 'terminal.json'; path.unlink()
        with self.assertRaises(ValueError): self.read()

    def test_truncated_stdout_and_status_are_not_accepted(self):
        self.produce()
        for name in ('stdout', 'bwrap-status'):
            path = self.output / checker.IDS[0] / name; original = path.read_bytes()
            path.write_bytes(original[:1])
            with self.subTest(name=name), self.assertRaises(ValueError): self.read()
            path.write_bytes(original)

    def test_symlink_hardlink_and_fifo_fail_closed(self):
        self.produce(); path = self.output / checker.IDS[0] / 'stdout'
        original = path.read_bytes(); target = self.parent / 'target'; target.write_bytes(original)
        for kind in ('symlink', 'hardlink', 'fifo'):
            path.unlink()
            if kind == 'symlink': path.symlink_to(target)
            elif kind == 'hardlink': os.link(target, path)
            else: os.mkfifo(path)
            with self.subTest(kind=kind), self.assertRaises((ValueError, OSError)): self.read()
            path.unlink(); path.write_bytes(original)

    def test_changed_original_eight_inputs_fail_capture_replay(self):
        self.produce()
        for name in sorted(capture_fixture.capture.INPUT_NAMES):
            path = self.inputs / name; original = path.read_bytes(); path.write_bytes(original + b' ')
            with self.subTest(name=name), self.assertRaises((ValueError, OSError)): self.read()
            path.write_bytes(original)

    def test_original_identity_and_capture_checkpoint_cannot_be_substituted(self):
        self.produce()
        for key in ('invocation_id', 'binding_sha256', 'operation_id'):
            changed = dict(self.request, **{key:'different'})
            with self.subTest(key=key), self.assertRaises(ValueError): self.read(request=changed)
        for key in ('checkpoint_id', 'artifact_sha256', 'input_manifest_sha256'):
            changed = dict(self.result, **{key:'different'})
            with self.subTest(key=key), self.assertRaises(ValueError): self.read(result=changed)

    def test_case_original_command_input_and_output_binding(self):
        self.produce(); root = self.output / checker.IDS[0]
        for name in ('input.csv', 'work/output.json', 'output.raw'):
            path = root / name; original = path.read_bytes(); path.write_bytes(b'changed')
            with self.subTest(name=name), self.assertRaises(ValueError): self.read()
            path.write_bytes(original)
        path = root / 'intent.json'
        self.rewrite(path, lambda value: value['argv'].append('--arbitrary'))
        with self.assertRaises(ValueError): self.read()

    def test_unknown_process_tool_failure_and_bool_types_rejected(self):
        self.produce(); path = self.output / checker.IDS[0] / 'terminal.json'; original = path.read_bytes()
        for key, value in (('exit_code', 127), ('exit_code', True), ('eof', False), ('reaped', False),
                           ('launch_attempted', False), ('cleanup_errors', [{'step':'wait'}]),
                           ('attempted_at_ns', True), ('duration_seconds', True)):
            self.rewrite(path, lambda row: row['process'].update({key:value}))
            with self.subTest(key=key, value=value), self.assertRaises(ValueError): self.read()
            path.write_bytes(original)

    def test_duplicate_and_extra_result_fields_rejected(self):
        self.produce(); path = self.output / 'result.json'; original = path.read_bytes()
        path.write_bytes(b'{"status":"observed","status":"observed"}')
        with self.assertRaises(ValueError): self.read(pin=checker.digest(path.read_bytes()))
        path.write_bytes(original)
        self.rewrite(path, lambda value: value.update(writer_stop_confirmed=True))
        with self.assertRaises(ValueError): self.read(pin=checker.digest(path.read_bytes()))

    def test_read_only_repeat_and_stable_spec_binding(self):
        self.produce(); one = self.read(); two = self.read()
        self.assertEqual(one, two)
        restored = consumer.NativeCheckResultReader(capture_bridge=self.fixture.bridge, output_root=self.output)
        self.assertEqual(restored.binding, self.reader.binding)
        self.assertEqual(restored.spec['capture_binding'], self.fixture.bridge.binding)
        self.reader.spec['output_root'] = str(self.parent)
        with self.assertRaises(ValueError): self.read()

    def test_output_directory_replaced_after_construction_rejected(self):
        self.produce(); old = self.parent / 'old'; self.output.rename(old); self.output.mkdir(mode=0o700)
        with self.assertRaises(ValueError): self.read()

    def test_drift_during_final_original_capture_recheck_rejected(self):
        self.produce(); original = self.fixture.bridge.replay; calls = []
        def replay(**kwargs):
            value = original(**kwargs); calls.append(True)
            if len(calls) == 2: (self.output / checker.IDS[0] / 'stdout').write_bytes(b'late change')
            return value
        with patch.object(self.fixture.bridge, 'replay', side_effect=replay), self.assertRaises(ValueError): self.read()

    def test_oversized_raw_rejected_before_business_interpretation(self):
        self.produce(); (self.output / checker.IDS[0] / 'stdout').write_bytes(b'x' * (checker.LIMIT + 1))
        with self.assertRaises(ValueError): self.read()

    def test_protected_root_overlap_rejected(self):
        with self.assertRaises(ValueError):
            consumer.NativeCheckResultReader(capture_bridge=self.fixture.bridge, output_root=self.fixture.exports)

