"""Exact 12 fake orchestration +8 write-routing cases, after isolated preflight.

No real Docker, subprocess, bootstrap, recorder, checker or Gate execution.
Only owned temporary filesystem writes and mocked transport/process observations.
All candidate imports remain inside the reviewed cached offline container.
"""
import contextlib
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
import traceback
import unittest
from unittest.mock import patch
import subprocess

ROOT = Path('/input')
SOURCE = ROOT / "source"
SUITES = (('test_control', 'OrchestrationTests', 'candidate/test_control.py'), ('test_postprocess_contract', 'PostprocessContractTests', 'candidate/test_postprocess_contract.py'))

LIMIT = 16384
TRACE_LIMIT = 24576


def require(value, reason):
    if not value: raise AssertionError(reason)


def digest(raw): return hashlib.sha256(raw).hexdigest()


def input_hashes(pin):
    raw = (ROOT / 'input-manifest.json').read_bytes()
    require(digest(raw) == pin, 'manifest_changed')
    rows = json.loads(raw)['sha256']
    actual = {}
    for name, expected in rows.items():
        path = ROOT / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 2*1024*1024,
                'fixed_regular_input_required')
        actual[name] = digest(path.read_bytes())
        require(actual[name] == expected, 'frozen_source_changed')
    return actual


def locations(traceback):
    rows = []
    while traceback is not None:
        name = Path(traceback.tb_frame.f_code.co_filename).name
        rows.append(dict(file=name if re.fullmatch('[A-Za-z0-9_.-]{1,80}', name) else 'unknown-source',
                         line=traceback.tb_lineno))
        traceback = traceback.tb_next
    return rows[-16:]


class BoundedText(io.StringIO):
    def write(self, value):
        require(len((self.getvalue() + value).encode()) <= LIMIT, 'test_output_bound')
        return super().write(value)


class Result(unittest.TestResult):
    def __init__(self, expected):
        super().__init__()
        self.expected = set(expected)
        self.cases = {}
        self.raw_failures = []
        self.trace_bytes = 0
        self.trace_truncated = False

    def startTest(self, test):
        key = test.id()
        require(key in self.expected and key not in self.cases, 'unexpected_or_duplicate_test')
        self.cases[key] = dict(name=key, passed=False, outcome='started')
        super().startTest(test)

    def bad(self, test, outcome, error=None):
        row = self.cases[test.id()]
        row.update(passed=False, outcome=outcome)
        if error:
            row.update(error_type=error[0].__name__, locations=locations(error[2]))
            raw = ''.join(traceback.format_exception(*error)).encode('utf-8')
            remaining = max(0, TRACE_LIMIT - self.trace_bytes)
            selected = raw[:remaining]
            if len(selected) != len(raw): self.trace_truncated = True
            if selected:
                self.raw_failures.append(dict(test=test.id(), traceback=selected.decode('utf-8', errors='replace')))
                self.trace_bytes += len(selected)

    def addSuccess(self, test):
        self.cases[test.id()].update(passed=True, outcome='passed')
        super().addSuccess(test)

    def addFailure(self, test, error):
        self.bad(test, 'failure', error); super().addFailure(test, error)

    def addError(self, test, error):
        self.bad(test, 'error', error); super().addError(test, error)

    def addSkip(self, test, reason):
        self.bad(test, 'skipped'); super().addSkip(test, 'not_accepted')

    def addExpectedFailure(self, test, error):
        self.bad(test, 'expected_failure', error); super().addExpectedFailure(test, error)

    def addUnexpectedSuccess(self, test):
        self.bad(test, 'unexpected_success'); super().addUnexpectedSuccess(test)

    def addSubTest(self, test, subtest, error):
        if error is not None: self.bad(test, 'subtest_failure', error)
        super().addSubTest(test, subtest, error)


def children_gone():
    # PID 1 may adopt exited helper descendants. Reap only this process's
    # children. Do not manufacture a stop proof by ignoring remaining PIDs.
    deadline = time.monotonic() + 5
    while True:
        for _ in range(256):
            try: child, _ = os.waitpid(-1, os.WNOHANG)
            except ChildProcessError: break
            if child == 0: break
        remaining = sorted(name for name in os.listdir('/proc') if name.isdigit())
        if remaining == ['1']: return True
        if time.monotonic() >= deadline: return False
        time.sleep(0.05)


def main():
    report = dict(format='v4-linux-quality-domain-contract/1',source_scope='synthetic_orchestration_and_write_routing',
        test_count=0,passed=0,failed=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0,
        unit_cases=[],input_hashes_unchanged=False,cleanup_confirmed=False,
        orchestration_cases=12,postprocess_route_cases=8,subprocess_attempts=0,
        orchestration_api_exercised=False,exclusive_writer_api_exercised=False,
        fake_transport_only=True,provider_live=False,browser_execution=False,http_execution=False,
        engineering_accepted=False,installation_performed=False,execution_admitted=False,
        actual_bootstrap_execution=False,real_checker_execution=False,recorder_execution=False,
        actual_case_container_execution=False,collector_execution=False,gate_execution=False,
        original_website_or_volume_access=False)
    phase = 'entry'; start = time.monotonic(); before = None; tmp_before = None
    result = None; output = BoundedText(); error_output = BoundedText(); expected = []
    try:
        require(sys.platform == 'linux' and os.getpid() == 1 and sys.flags.isolated and sys.flags.dont_write_bytecode,
                'fixed_isolated_entry_required')
        require(len(sys.argv) == 2 and sys.argv[0] == '/input/domain-validation-harness.py' and
                re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'fixed_manifest_argument_required')
        before = input_hashes(sys.argv[1])
        tmp_before = set(os.listdir('/tmp'))
        require(sorted(name for name in os.listdir('/proc') if name.isdigit()) == ['1'], 'unexpected_initial_process')
        contract = json.loads((ROOT / 'suite-contract.json').read_bytes())
        require(contract['format'] == 'v4-linux-quality-domain-suites/1' and
                [row['module'] for row in contract['suites']] == [row[0] for row in SUITES], 'fixed_suite_contract_required')
        report['source_sha'] = contract['source_sha']
        sys.path.insert(0, str(SOURCE))
        sys.path.insert(0, str(SOURCE / 'candidate'))
        for selector in ('V4_TEST_RECORDER_ORCHESTRATION','V4_TEST_POSTPROCESS_CONTRACT'):
            os.environ[selector]='1'  # Test selectors only, after independently checked preflight.
        phase = 'fixed_imports'
        def forbidden(*args,**kwargs):
            report['subprocess_attempts']+=1
            raise AssertionError('real subprocess is outside this fake-contract suite')
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error_output), \
                patch.object(subprocess,'Popen',forbidden),patch.object(os,'system',forbidden):
            suite = unittest.TestSuite()
            loader = unittest.TestLoader()
            for index, (module_name, class_name, relative) in enumerate(SUITES):
                row = contract['suites'][index]
                require(row['class'] == class_name and row['path'] == relative, 'suite_identity_changed')
                module = importlib.import_module(module_name)
                require(Path(module.__file__) == SOURCE / relative, 'test_import_origin_changed')
                cls = getattr(module, class_name)
                require(loader.getTestCaseNames(cls) == row['methods'], 'test_method_set_changed')
                expected.extend(module_name + '.' + class_name + '.' + name for name in row['methods'])
                suite.addTests(loader.loadTestsFromTestCase(cls))
            require(suite.countTestCases() == contract['expected_test_count'] == len(expected), 'test_count_changed')
            phase = 'fixed_suites'
            result = Result(expected)
            suite.run(result)
            require('framework.quality.collector' in sys.modules, 'fixed_writer_loaded')
            report['dependency_imports_required']=False  # 118 installed bytes already checked before candidate import.
            source_origins={}
            for name,loaded in list(sys.modules.items()):
                if not (name.startswith('framework.') or name.startswith('scripts.')) or getattr(loaded,'__file__',None) is None:
                    continue
                path=Path(loaded.__file__)
                require(path.is_relative_to(SOURCE),'candidate_import_origin_changed')
                key='source/'+path.relative_to(SOURCE).as_posix()
                require(key in before and digest(path.read_bytes())==before[key],'loaded_candidate_changed')
                source_origins[name]=key
            report['source_module_origins']=source_origins
        require(result.testsRun == len(expected) and all(r['passed'] for r in result.cases.values()) and
                not result.failures and not result.errors and not result.skipped and
                not result.expectedFailures and not result.unexpectedSuccesses and report['subprocess_attempts']==0, 'all_fixed_tests_required')
    except BaseException as error:
        report.update(failure_phase=phase, failure_type=type(error).__name__, failure_locations=locations(error.__traceback__))
        raw = ''.join(traceback.format_exception(type(error), error, error.__traceback__)).encode('utf-8')
        # Separate bounded control failure; testcase tracebacks remain below.
        report['control_failure_traceback'] = raw[:8192].decode('utf-8', errors='replace')
        report['control_traceback_truncated'] = len(raw) > 8192
    finally:
        if result is not None:
            report.update(test_count=result.testsRun, passed=sum(row['passed'] for row in result.cases.values()),
                failed=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
                expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses),
                unit_cases=list(result.cases.values()), raw_failure_tracebacks=result.raw_failures,
                raw_failure_tracebacks_truncated=result.trace_truncated)
            writer='test_postprocess_contract.PostprocessContractTests.test_only_two_ordered_original_paths_route_to_distinct_exclusive_outputs'
            orchestration='test_control.OrchestrationTests.test_bootstrap_fixed_output_publication_keeps_original_files'
            report['orchestration_api_exercised']=result.cases.get(orchestration,{}).get('passed') is True
            report['exclusive_writer_api_exercised']=result.cases.get(writer,{}).get('passed') is True
        report.update(stdout_sha256=digest(output.getvalue().encode()), stderr_sha256=digest(error_output.getvalue().encode()),
            captured_stdout=output.getvalue(), captured_stderr=error_output.getvalue(),
            raw_output_limit_bytes_per_stream=LIMIT)
        try:
            report['input_hashes_unchanged'] = before is not None and input_hashes(sys.argv[1]) == before
            report['remaining_children_gone'] = children_gone()
            report['temporary_fixture_cleanup'] = tmp_before is not None and set(os.listdir('/tmp')) == tmp_before
            report['cleanup_confirmed'] = report['remaining_children_gone'] and report['temporary_fixture_cleanup']
        except BaseException as error:
            report['cleanup_observation_error'] = type(error).__name__
    report['elapsed_seconds'] = round(time.monotonic() - start, 3)
    raw = json.dumps(report,sort_keys=True,separators=(',', ':'),allow_nan=False,ensure_ascii=False)
    require(len(raw.encode()) <= 256*1024, 'bounded_final_report')
    print(raw, flush=True)
    return 0 if ('failure_phase' not in report and report['test_count'] == len(expected) and expected and
                 report['passed'] == len(expected) and report['subprocess_attempts']==0 and report['input_hashes_unchanged'] and report['cleanup_confirmed']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
