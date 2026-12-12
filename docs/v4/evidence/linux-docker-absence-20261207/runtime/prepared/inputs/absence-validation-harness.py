"""Fixed Linux document mock-recorder and v1/v2 aggregation/Gate suites after exact isolated preflight.

No host entry, provider, browser, HTTP service or acceptance signatures. Owned temporary Git is exercised. Actual recorder APIs use only a fake pipe/daemon boundary; the direct capture test mocks Popen/selector. No real recorder CLI or checker executes. Aggregation and Gate APIs read only synthetic external records.
The outside controller bounds and removes the exact container on any outcome.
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

ROOT = Path('/input')
SOURCE = ROOT / "source"
SUITES = (('test_linux_document_recorder', 'LinuxDocumentRecorderTests', 'tests/quality/test_linux_document_recorder.py'), ('test_linux_recorder_contract', 'LinuxRecorderContractTests', 'tests/quality/test_linux_recorder_contract.py'), ('test_linux_quality_receipt', 'LinuxQualityReceiptTests', 'tests/quality/test_linux_quality_receipt.py'), ('test_linux_absence_protocol', 'LinuxAbsenceProtocolTests', 'tests/quality/test_linux_absence_protocol.py'), ('test_absence', 'AbsenceTests', 'candidate/test_absence.py'))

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
    report = dict(format='v4-linux-docker-absence/1', source_scope='exact_absence_bytes_and_synthetic_recorder_v1_v2_receipts_gate',
        test_count=0, passed=0, failed=0, errors=0, skipped=0, expected_failures=0,
        unexpected_successes=0, unit_cases=[], input_hashes_unchanged=False, cleanup_confirmed=False,
        provider_live=False, browser_execution=False, http_execution=False, engineering_accepted=False,
        installation_performed=False, execution_admitted=False, fixture_actual_execution=False,
        worker_execution_scope='none', generic_worker_admitted=False,
        real_checker_execution=False, collector_execution=False, gate_execution=False,
        absence_product_case_count=8, absence_external_case_count=16, original_regression_case_count=65,
        finalizer_scope='exact_finally_AST_with_fake_dependencies_not_complete_main',
        synthetic_receipt_case_count=29, synthetic_v2_case_count=16, recorder_api_case_count=20,
        recorder_api_exercised=False, synthetic_daemon_only=True, recorder_daemon_effects=False, recorder_execution=False, actual_case_container_execution=False,
        aggregation_api_exercised=False, gate_api_exercised=False)
    phase = 'entry'; start = time.monotonic(); before = None; tmp_before = None
    result = None; output = BoundedText(); error_output = BoundedText(); expected = []
    try:
        require(sys.platform == 'linux' and os.getpid() == 1 and sys.flags.isolated and sys.flags.dont_write_bytecode,
                'fixed_isolated_entry_required')
        require(len(sys.argv) == 2 and sys.argv[0] == '/input/absence-validation-harness.py' and
                re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'fixed_manifest_argument_required')
        before = input_hashes(sys.argv[1])
        tmp_before = set(os.listdir('/tmp'))
        require(sorted(name for name in os.listdir('/proc') if name.isdigit()) == ['1'], 'unexpected_initial_process')
        contract = json.loads((ROOT / 'suite-contract.json').read_bytes())
        require(contract['format'] == 'v4-linux-docker-absence-suites/1' and
                [row['module'] for row in contract['suites']] == [row[0] for row in SUITES], 'fixed_suite_contract_required')
        report['source_sha'] = contract['source_sha']
        sys.path.insert(0, str(SOURCE))
        sys.path.insert(0, str(SOURCE / 'tests/quality'))
        sys.path.insert(0, str(SOURCE / 'candidate'))
        for selector in ('V4_TEST_LINUX_QUALITY_RECEIPT','V4_TEST_LINUX_RECORDER_CONTRACT','V4_TEST_LINUX_DOCUMENT_RECORDER','V4_TEST_LINUX_ABSENCE_PROTOCOL','V4_TEST_DOCKER_ABSENCE'):
            os.environ[selector]='1'  # Test selectors only, after independently checked preflight.
        phase = 'fixed_imports'
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error_output):
            suite = unittest.TestSuite()
            loader = unittest.TestLoader()
            for index, (module_name, class_name, relative) in enumerate(SUITES):
                row = contract['suites'][index]
                require(row['class'] == class_name and row['path'] == relative, 'suite_identity_changed')
                module = importlib.import_module(module_name)
                require(Path(module.__file__) == SOURCE / relative, 'test_import_origin_changed')
                cls = getattr(module, class_name)
                require(cls.__module__ == module_name, 'imported_class_cannot_be_discovered')
                require(loader.getTestCaseNames(cls) == row['methods'], 'test_method_set_changed')
                expected.extend(module_name + '.' + class_name + '.' + name for name in row['methods'])
                suite.addTests(loader.loadTestsFromTestCase(cls))
            require(suite.countTestCases() == contract['expected_test_count'] == len(expected), 'test_count_changed')
            phase = 'fixed_suites'
            result = Result(expected)
            suite.run(result)
            require('framework.lite.linux_quality_handoff' in sys.modules, 'fixed_module_loaded')
            dependencies = json.loads((ROOT / 'dependency-contract.json').read_bytes())
            site = Path(dependencies['site_root'])
            origins = {}
            for name in ('attr','attrs','jsonschema','jsonschema_specifications','referencing','rpds','typing_extensions'):
                loaded = sys.modules[name]
                origin = Path(loaded.__file__)
                require(origin.is_relative_to(site) and str(origin.relative_to(site)) in dependencies['sha256'], 'dependency_origin_changed')
                require(digest(origin.read_bytes()) == dependencies['sha256'][str(origin.relative_to(site))], 'loaded_dependency_changed')
                origins[name] = str(origin)
            report['dependency_origins'] = origins
            for cls_module in (sys.modules['test_absence'].AbsenceTests.control, sys.modules['test_absence'].AbsenceTests.runner):
                path = Path(cls_module.__file__)
                key = 'source/' + path.relative_to(SOURCE).as_posix()
                require(path.parent == SOURCE/'candidate' and key in before and digest(path.read_bytes()) == before[key], 'external_candidate_origin_changed')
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
                not result.expectedFailures and not result.unexpectedSuccesses, 'all_fixed_tests_required')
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
            report['fixture_actual_execution'] = False
            positive = 'test_linux_quality_receipt.LinuxQualityReceiptTests.test_complete_synthetic_receipt_reaches_real_gate_without_spawning_or_acceptance'
            report['aggregation_api_exercised'] = result.cases.get(positive, {}).get('passed') is True
            report['gate_api_exercised'] = report['aggregation_api_exercised']
            recorder_positive='test_linux_document_recorder.LinuxDocumentRecorderTests.test_record_real_producer_original_raw_snapshots_and_final_operation_hash'
            v2_positive='test_linux_recorder_contract.LinuxRecorderContractTests.test_created_then_real_shaped_stopped_passes_without_running_observation'
            report['recorder_api_exercised']=(result.cases.get(recorder_positive,{}).get('passed') is True and
                result.cases.get(v2_positive,{}).get('passed') is True)
            report['collector_execution'] = report['aggregation_api_exercised']
            report['gate_execution'] = report['gate_api_exercised']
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
                 report['passed'] == len(expected) and report['input_hashes_unchanged'] and report['cleanup_confirmed']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
