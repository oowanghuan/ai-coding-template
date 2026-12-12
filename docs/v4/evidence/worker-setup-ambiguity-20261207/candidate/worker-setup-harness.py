"""Fixed isolated validation: 19 original tests plus two ambiguity regressions and three local CLI smokes.

Prepared source only. The reviewed outside controller and preflight own runtime
admission. No host execution, browser, shell, package manager or provider. Actual
collect/plan observations describe this container, never the physical Ubuntu node.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import resource
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest


ROOT = Path('/input')
SOURCE = ROOT / 'source'
TEST_PATH = SOURCE / 'tests/onboarding/test_node_setup.py'
CLI = SOURCE / 'scripts/v4_worker_setup.py'
EXPECTED_TESTS = ('test_ambiguous_package_names_preserve_every_mentioned_target_as_unknown', 'test_changed_observation_retains_original_operation_when_reconciled', 'test_cli_collect_and_plan_need_no_input_file_or_json_edit', 'test_collect_uses_fixed_sources_and_drops_unselected_system_metadata', 'test_exact_release_plan_is_deterministic_data_and_not_installation', 'test_existing_binary_or_symlink_is_preserved_not_verified_installed', 'test_fixed_reader_changed_source_is_not_a_stable_observation', 'test_fixed_reader_rejects_file_size_before_read_and_never_executes', 'test_fixed_reader_rejects_links_nonregular_and_preserves_read_failure_kinds', 'test_malformed_quotes_and_missing_dpkg_status_remain_unknown', 'test_missing_dependency_cannot_request_unpinned_package_install', 'test_missing_package_database_is_not_evidence_of_package_absence', 'test_missing_unknown_version_and_latest_do_not_select_release', 'test_nonexecutable_wrong_kind_and_unresolved_symlink_dependency_block', 'test_original_unknown_or_committed_receipt_never_replans_or_asserts_effects', 'test_poisoned_extra_fields_or_fact_types_rejected_even_if_rehashed', 'test_unknown_location_is_not_absence', 'test_unsupported_or_unknown_system_and_other_cli_do_not_gain_admission', 'test_user_symlink_metadata_and_poisoned_program_are_never_executed', 'test_valid_database_without_target_retains_missing_semantics', 'test_wrong_receipt_or_rehashed_artifact_modification_rejected')
ENV = dict(HOME='/tmp/home', TMPDIR='/tmp', LANG='C.UTF-8', LC_ALL='C.UTF-8',
           HOSTNAME='v4-worker-setup', PATH='/usr/bin:/bin', PLAYWRIGHT_BROWSERS_PATH='/ms-playwright',
           PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
LIMIT = 65536


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_input(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 2 * 1024 * 1024,
            'fixed_regular_input_required')
    return path.read_bytes()


def input_hashes(pin):
    raw = read_input(ROOT / 'input-manifest.json')
    require(digest(raw) == pin, 'manifest_changed')
    expected = json.loads(raw)['sha256']
    observed = {}
    for name, expected_hash in expected.items():
        observed[name] = digest(read_input(ROOT / name))
        require(observed[name] == expected_hash, 'source_changed')
    observed['input-manifest.json'] = pin
    return observed


def locations(traceback):
    rows = []
    while traceback is not None:
        name = Path(traceback.tb_frame.f_code.co_filename).name
        rows.append(dict(file=name if re.fullmatch('[A-Za-z0-9_.-]{1,80}', name) else 'unknown-source',
                         line=traceback.tb_lineno))
        traceback = traceback.tb_next
    return rows[-16:]


class BoundedText(io.StringIO):
    def write(self, text):
        require(len((self.getvalue() + text).encode('utf-8')) <= LIMIT, 'unit_output_limit')
        return super().write(text)


class Result(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.cases = {}

    def startTest(self, test):
        name = test._testMethodName
        require(name in EXPECTED_TESTS and name not in self.cases, 'unexpected_or_duplicate_test')
        self.cases[name] = dict(name=name, passed=False, outcome='started')
        super().startTest(test)

    def bad(self, test, outcome, error=None):
        row = self.cases[test._testMethodName]
        row.update(passed=False, outcome=outcome)
        if error:
            row.update(error_type=error[0].__name__, locations=locations(error[2]))

    def addSuccess(self, test):
        self.cases[test._testMethodName].update(passed=True, outcome='passed')
        super().addSuccess(test)

    def addFailure(self, test, error):
        self.bad(test, 'failed', error); super().addFailure(test, error)

    def addError(self, test, error):
        self.bad(test, 'error', error); super().addError(test, error)

    def addSkip(self, test, reason):
        self.bad(test, 'skipped'); super().addSkip(test, 'not_allowed_for_acceptance')

    def addExpectedFailure(self, test, error):
        self.bad(test, 'expected_failure', error); super().addExpectedFailure(test, error)

    def addUnexpectedSuccess(self, test):
        self.bad(test, 'unexpected_success'); super().addUnexpectedSuccess(test)

    def addSubTest(self, test, subtest, error):
        if error is not None:
            self.bad(test, 'subtest_failure', error)
        super().addSubTest(test, subtest, error)


def output_limit():
    resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))


def smoke(name, arguments):
    row = dict(name=name, passed=False, child_stopped=False, process_group_gone=False)
    proc = None
    errors = []
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as error_output:
        try:
            proc = subprocess.Popen(['/usr/bin/python3', '-I', '-B', str(CLI), *arguments],
                stdin=subprocess.DEVNULL, stdout=output, stderr=error_output, env=ENV,
                cwd='/tmp', start_new_session=True, preexec_fn=output_limit)
            proc.wait(timeout=10)
        except Exception as error:
            errors.append(type(error).__name__)
        finally:
            if proc is not None:
                try:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    proc.wait(timeout=3)
                    row['child_stopped'] = True
                    try:
                        os.killpg(proc.pid, 0)
                    except ProcessLookupError:
                        row['process_group_gone'] = True
                except Exception as error:
                    errors.append(type(error).__name__)
        output.seek(0); error_output.seek(0)
        raw = output.read(LIMIT + 1); stderr = error_output.read(LIMIT + 1)
        row.update(exit_code=proc.returncode if proc else None, stdout_bytes=len(raw),
                   stderr_bytes=len(stderr), stdout_sha256=digest(raw), stderr_sha256=digest(stderr),
                   errors=errors)
        if not errors and row['child_stopped'] and row['process_group_gone'] and len(raw) <= LIMIT and len(stderr) <= LIMIT:
            try:
                value = json.loads(raw)
                if name == 'collect_json':
                    row['passed'] = proc.returncode == 0 and value['format'] == 'worker-node-observation/1'
                    row['observation_sha256'] = value['observation_sha256']
                else:
                    row['passed'] = (value['format'] == 'worker-setup-plan/1' and
                        value['effects_implemented'] is False and value['installation_authorized'] is False and
                        value['readiness']['authenticated'] == value['readiness']['registered'] == 'unknown' and
                        value['readiness']['execution_admitted'] == 'not_checked' and
                        value['readiness']['schedulable'] is False and
                        proc.returncode == (0 if value['status'] == 'reviewable_proposal' else 2))
                    if name == 'plan_missing_version_json':
                        row['passed'] = row['passed'] and value['status'] == 'blocked' and 'exact_cli_version_required' in value['blockers'] and value['artifact'] is None
                    else:
                        row['passed'] = row['passed'] and value['intent']['version'] == '0.174.0' and value['artifact']['sha256'] == 'c354d08714521549f1b7f68de00c1eceab1672ef621f421e803ba056a7a51013'
                    row.update(plan_status=value['status'], plan_sha256=value['plan_sha256'], blockers=value['blockers'])
                # These are fixed original product projections, not OS secrets;
                # preserve the actual collect/plan JSON for independent checking.
                row['result'] = value
            except (ValueError, TypeError, KeyError):
                row['passed'] = False
                row['parse_error'] = True
    return row


def main():
    result = dict(format='v4-worker-setup-validation/1', scope='isolated_container_only_not_ubuntu_node',
        test_count=0, passed=0, failed=0, errors=0, skipped=0, unit_cases=[], cli_cases=[],
        cli_smoke_count=0, cli_smoke_passed=0, input_hashes_unchanged=False, cleanup_confirmed=False,
        browser_execution=False, provider_live=False, installation_performed=False, execution_admitted=False)
    started = time.monotonic()
    before = None
    tmp_before = None
    phase = 'entry'
    try:
        require(sys.platform == 'linux' and sys.flags.isolated and sys.flags.dont_write_bytecode,
                'fixed_isolated_python_required')
        require(len(sys.argv) == 2 and sys.argv[0] == '/input/worker-setup-harness.py' and
                re.fullmatch('[0-9a-f]{64}', sys.argv[1]), 'fixed_entry_required')
        before = input_hashes(sys.argv[1])
        tmp_before = set(os.listdir('/tmp'))
        require([name for name in os.listdir('/proc') if name.isdigit()] == ['1'], 'unexpected_initial_child')
        # Original source is namespace-packaged; exclude site/dist packages so
        # a same-name installed regular package cannot replace the tested modules.
        sys.path[:] = [str(SOURCE)] + [path for path in sys.path if path and
            'site-packages' not in path and 'dist-packages' not in path and path.startswith('/usr/')]
        phase = 'unit_import'
        out, err = BoundedText(), BoundedText()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            spec = importlib.util.spec_from_file_location('fixed_test_node_setup', TEST_PATH)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            for name, path in [('framework.local.node_setup', SOURCE / 'framework/local/node_setup.py'),
                               ('scripts.v4_worker_setup', CLI)]:
                require(Path(sys.modules[name].__file__) == path, 'wrong_import_origin')
                require(digest(read_input(path)) == before[str(path.relative_to(ROOT))], 'loaded_source_changed')
            require(Path(module.__file__) == TEST_PATH, 'wrong_test_origin')
            loader = unittest.TestLoader()
            require(tuple(loader.getTestCaseNames(module.NodeSetupTests)) == EXPECTED_TESTS, 'fixed_test_names_required')
            suite = loader.loadTestsFromTestCase(module.NodeSetupTests)
            require(suite.countTestCases() == 21, 'fixed_test_count_required')
            phase = 'unit_tests'
            unit = Result()
            suite.run(unit)
        result.update(test_count=unit.testsRun, passed=sum(row['passed'] for row in unit.cases.values()),
            failed=len(unit.failures), errors=len(unit.errors), skipped=len(unit.skipped),
            unit_cases=list(unit.cases.values()), unit_stdout_sha256=digest(out.getvalue().encode()),
            unit_stderr_sha256=digest(err.getvalue().encode()),
            unit_failure_traces=[{'name':test.id(),'traceback':trace[:4096]} for test,trace in (unit.failures+unit.errors)[:8]],
            unit_stdout=out.getvalue()[:8192], unit_stderr=err.getvalue()[:8192])
        require(unit.testsRun == 21 and result['passed'] == 21 and not unit.failures and not unit.errors and
                not unit.skipped and not unit.expectedFailures and not unit.unexpectedSuccesses,
                'all_twenty_one_methods_must_pass')
        phase = 'cli_smoke'
        for name, arguments in [('collect_json', ['collect', '--json']),
                ('plan_exact_json', ['plan', '--cli', 'codex', '--version', '0.174.0', '--json']),
                ('plan_missing_version_json', ['plan', '--json'])]:
            row = smoke(name, arguments)
            result['cli_cases'].append(row)
            require(row['child_stopped'] and row['process_group_gone'], 'cli_stop_unknown')
        result['cli_smoke_count'] = len(result['cli_cases'])
        result['cli_smoke_passed'] = sum(row['passed'] for row in result['cli_cases'])
        require(result['cli_smoke_count'] == result['cli_smoke_passed'] == 3, 'three_cli_smokes_must_pass')
    except BaseException as error:
        result['failure_phase'] = phase
        result['failure_type'] = type(error).__name__
        result['failure_locations'] = locations(error.__traceback__)
    finally:
        try:
            after = input_hashes(sys.argv[1])
            result['input_hashes_unchanged'] = before is not None and before == after
            result['input_hashes_after'] = after
            result['cleanup_confirmed'] = (tmp_before is not None and set(os.listdir('/tmp')) == tmp_before and
                sorted(name for name in os.listdir('/proc') if name.isdigit()) == ['1'] and
                all(row['child_stopped'] and row['process_group_gone'] for row in result['cli_cases']))
        except BaseException:
            result['cleanup_or_input_observation_unavailable'] = True
    result['elapsed_seconds'] = round(time.monotonic() - started, 3)
    encoded = json.dumps(result, sort_keys=True, separators=(',', ':'), allow_nan=False)
    require(len(encoded.encode()) <= 256 * 1024, 'bounded_report_required')
    print(encoded, flush=True)
    return 0 if ('failure_phase' not in result and result['passed'] == 21 and
                 result['cli_smoke_passed'] == 3 and result['input_hashes_unchanged'] and result['cleanup_confirmed']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
