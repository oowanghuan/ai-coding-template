"""11 fixed parent-death diagnostics; owned files and fake proc/pidfd/signal/clock only.
No actual bwrap, resource limits, large allocation, service, provider or checker execution.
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

ROOT = Path('/input')
SOURCE = ROOT / "source"
SUITES = (('test_parent_death_diagnostics', 'ParentDeathDiagnosticTests', 'test_parent_death_diagnostics.py'),)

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
    report = dict(format='v4-single-level-checker-parent-death-diagnostic-validation/1', source_scope='parent_death_diagnostics_fake_kernel_and_owned_files',
        test_count=0, passed=0, failed=0, errors=0, skipped=0, expected_failures=0,
        unexpected_successes=0, unit_cases=[], input_hashes_unchanged=False, cleanup_confirmed=False,
        provider_live=False, browser_execution=False, http_execution=False, engineering_accepted=False,
        installation_performed=False, execution_admitted=False, linux_fixture_runner_execution=False, checker_transport="synthetic_canary_manager_transport",
        worker_execution_scope='none', owned_process_regression_enabled=False, cgroup_effects=False, service_execution=False, dbus_execution=False, bwrap_execution=False, generic_worker_admitted=False,
        real_checker_execution=False, collector_execution=False, gate_execution=False,
        native_process_execution=False, proxy_socket_execution=False)
    phase = 'entry'; start = time.monotonic(); before = None; tmp_before = None
    result = None; output = BoundedText(); error_output = BoundedText(); expected = []
    try:
        require(sys.platform == 'linux' and os.getpid() == 1 and sys.flags.isolated and sys.flags.dont_write_bytecode,
                'fixed_isolated_entry_required')
        require(len(sys.argv) == 2 and sys.argv[0] == '/input/manager-validation-harness.py' and
                re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'fixed_manifest_argument_required')
        before = input_hashes(sys.argv[1])
        tmp_before = set(os.listdir('/tmp'))
        require(sorted(name for name in os.listdir('/proc') if name.isdigit()) == ['1'], 'unexpected_initial_process')
        contract = json.loads((ROOT / 'suite-contract.json').read_bytes())
        require(contract['format'] == 'v4-single-level-checker-parent-death-diagnostic-validation-suites/1' and
                [row['module'] for row in contract['suites']] == [row[0] for row in SUITES], 'fixed_suite_contract_required')
        report['source_sha'] = contract['source_sha']
        sys.path.insert(0,str(SOURCE))
        os.environ['V4_TEST_SINGLE_LEVEL_CHECKER_CANARY_MANAGER']='1'
        phase = 'fixed_imports'
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error_output), contextlib.ExitStack() as guarded:
            targets=('subprocess.Popen','os.system','os.fork','os.execve','os.execv','os.posix_spawn',
                'os.posix_spawnp','os.pidfd_open','signal.pidfd_send_signal','os.kill','os.killpg',
                'socket.socket','resource.setrlimit','threading.Thread.start','select.poll')
            backstops={name:guarded.enter_context(patch(name,side_effect=AssertionError('mock-only effect backstop: '+name))) for name in targets}
            suite = unittest.TestSuite()
            loader = unittest.TestLoader()
            for index, (module_name, class_name, relative) in enumerate(SUITES):
                row = contract['suites'][index]
                require(row['class'] == class_name and row['path'] == relative, 'suite_identity_changed')
                module = importlib.import_module(module_name)
                require(Path(module.__file__).resolve() == (SOURCE / relative).resolve(), 'test_import_origin_changed')
                cls = getattr(module, class_name)
                require(cls.__module__ == module_name, 'imported_class_cannot_be_discovered')
                require(loader.getTestCaseNames(cls) == row['methods'], 'test_method_set_changed')
                expected.extend(module_name + '.' + class_name + '.' + name for name in row['methods'])
                suite.addTests(loader.loadTestsFromTestCase(cls))
            require(suite.countTestCases() == contract['expected_test_count'] == len(expected), 'test_count_changed')
            phase = 'fixed_suites'
            result = Result(expected)
            suite.run(result)
            report['source_module_origins']={'test_parent_death_diagnostics':'source/test_parent_death_diagnostics.py'}
            report['effect_backstop_calls']={name:guard.call_count for name,guard in backstops.items()}
            require(all(count==0 for count in report['effect_backstop_calls'].values()),'unexpected real effect attempt')
            report['dependency_usage']='preflight hashes only; no third party candidate import'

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
