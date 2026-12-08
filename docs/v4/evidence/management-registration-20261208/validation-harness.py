"""20 exact pure registration contracts; no actual PMO writer, publication or subprocess effects.
Only frozen stdlib source definitions and explicit test methods load after preflight.
"""
import contextlib,hashlib,importlib,io,json,os,re,signal,socket,stat,subprocess,sys,time,traceback,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path('/input')
GUARDS=('subprocess.Popen','os.fork','os.forkpty','os.pidfd_open','os.kill','os.killpg','os._exit','os.execv','os.execve','os.execvp','os.execvpe','os.posix_spawn','os.posix_spawnp','os.system','signal.pidfd_send_signal','socket.socket')
AUDIT_EVENTS=('subprocess.Popen','os.fork','os.forkpty','os.posix_spawn','os.exec','os.kill','os.killpg','socket.__new__','socket.connect','socket.bind')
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


def main():
    report=dict(format='v4-management-registration-contract-result/1',test_count=0,passed=0,failed=0,errors=0,skipped=0,expected_failures=0,unexpected_successes=0,unit_cases=[],input_hashes_unchanged=False,cleanup_confirmed=False,candidate_host_imported=False,actual_pmo_write=False,publication_effect=False,provider_live=False,site_or_original_volume_accessed=False)
    calls={name:0 for name in GUARDS};audit_calls={name:0 for name in AUDIT_EVENTS};write_denials=[]
    def denied(name):
        def stop(*args,**kwargs):calls[name]+=1;raise AssertionError('unmocked effect: '+name)
        return stop
    def audit(event,args):
        if event in audit_calls:
            audit_calls[event]+=1;raise AssertionError('real effect audit: '+event)
        if event=='open' and len(args)>=3 and isinstance(args[0],(str,bytes,os.PathLike)):
            flags=args[2] or 0
            if flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
                path=Path(os.fsdecode(args[0])).absolute()
                if not path.is_relative_to('/tmp'):
                    write_denials.append(str(path));raise AssertionError('write outside owned tmp')
    before=None;tmp_before=None;result=None;expected=[];output=BoundedText();error_output=BoundedText();phase='entry'
    try:
        require(sys.platform=='linux' and os.getpid()==1 and sys.flags.isolated and sys.flags.dont_write_bytecode,'fixed admitted entry')
        require(len(sys.argv)==2 and sys.argv[0]=='/input/validation-harness.py' and re.fullmatch('[0-9a-f]{64}',sys.argv[1]),'fixed argument')
        before=input_hashes(sys.argv[1]);tmp_before=set(os.listdir('/tmp'))
        require(sorted(n for n in os.listdir('/proc') if n.isdigit())==['1'],'initial child process')
        contract=json.loads((ROOT/'suite-contract.json').read_bytes())
        require(contract['format']=='v4-management-registration-contract/1' and contract['count']==20,'fixed contract')
        require([(r['module'],r['cls'],r['path']) for r in contract['suites']]==[('test_management_registration','ManagementRegistrationTests','tests/console/test_management_registration.py')],'fixed suite paths')
        sys.path[:0]=[str(ROOT),str(ROOT/'tests/console')]
        # An audit hook is a second backstop underneath mockable Python APIs.
        # The outer network-none/credential-free container is the actual boundary.
        sys.addaudithook(audit)
        with contextlib.ExitStack() as effects,contextlib.redirect_stdout(output),contextlib.redirect_stderr(error_output):
            for label in GUARDS:
                owner,name=label.split('.')
                effects.enter_context(patch.object({'os':os,'signal':signal,'socket':socket,'subprocess':subprocess}[owner],name,side_effect=denied(label)))
            effects.enter_context(patch.object(time,'monotonic_ns',return_value=123456789))
            phase='fixed_imports';suite=unittest.TestSuite();loader=unittest.TestLoader()
            for row in contract['suites']:
                module=importlib.import_module(row['module']);require(Path(module.__file__)==ROOT/row['path'],'test origin')
                cls=getattr(module,row['cls']);require(cls.__module__==row['module'],'imported class rejected')
                require(loader.getTestCaseNames(cls)==row['methods'],'method set changed')
                for method in row['methods']:
                    expected.append(row['module']+'.'+row['cls']+'.'+method);suite.addTest(cls(method))
            require(len(expected)==len(set(expected))==suite.countTestCases()==20,'20 exact unique methods')
            require(Path(sys.modules['framework.local.management_amendment'].__file__)==ROOT/'framework/local/management_amendment.py','product origin')
            require(Path(sys.modules['framework.local.management_registration'].__file__)==ROOT/'framework/local/management_registration.py','registration product origin')
            phase='fixed_suites';result=Result(expected);suite.run(result)
            require(not any(calls.values()) and not any(audit_calls.values()) and not write_denials,'unexpected actual effect')
        require(result.testsRun==20 and all(r['passed'] for r in result.cases.values()) and not result.failures and not result.errors and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses,'all exact cases required')
    except BaseException as error:
        report.update(failure_phase=phase,failure_type=type(error).__name__)
        raw=''.join(traceback.format_exception(type(error),error,error.__traceback__)).encode()
        report['control_failure_traceback']=raw[:8192].decode(errors='replace');report['control_traceback_truncated']=len(raw)>8192
    finally:
        if result is not None:
            report.update(test_count=result.testsRun,passed=sum(r['passed'] for r in result.cases.values()),failed=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),expected_failures=len(result.expectedFailures),unexpected_successes=len(result.unexpectedSuccesses),unit_cases=list(result.cases.values()),raw_failure_tracebacks=result.raw_failures,raw_failure_tracebacks_truncated=result.trace_truncated)
        report.update(captured_stdout=output.getvalue(),captured_stderr=error_output.getvalue(),forbidden_effect_calls=calls,audit_effect_calls=audit_calls,write_denials=write_denials,clock_scope='fixed mocked monotonic_ns inside all candidate imports/tests')
        try:
            report['input_hashes_unchanged']=before is not None and input_hashes(sys.argv[1])==before
            report['remaining_children_gone']=sorted(n for n in os.listdir('/proc') if n.isdigit())==['1']
            report['temporary_fixture_cleanup']=tmp_before is not None and set(os.listdir('/tmp'))==tmp_before
            report['cleanup_confirmed']=report['remaining_children_gone'] and report['temporary_fixture_cleanup']
        except BaseException as error:report['cleanup_error']=type(error).__name__
    raw=json.dumps(report,sort_keys=True,separators=(',',':'),allow_nan=False)
    require(len(raw.encode())<=256*1024,'bounded result');print(raw,flush=True)
    return 0 if 'failure_phase' not in report and report['passed']==20 and report['input_hashes_unchanged'] and report['cleanup_confirmed'] and not any(calls.values()) and not any(audit_calls.values()) and not write_denials else 1

if __name__=='__main__':raise SystemExit(main())
