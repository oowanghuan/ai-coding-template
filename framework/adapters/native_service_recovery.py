"""Read-only recovery observer for one externally admitted native service.

An independently authenticated boundary review is a trusted constructor input,
not an approval created by this module. It must cover the *actual* exec/tool
policy, protected recorder and irreversible launch reservation. The review's
referenced original evidence is retained and re-read. A sandbox-only canary,
empty cgroup, configuration hash or candidate-written success flag is not that
review. Without it this observer cannot be configured.

This module does not stop processes, create evidence, run a checker, renew an
authorization or mutate Store. RecoveryController performs the original CAS.
The trusted console supervisor may remain alive: the review must establish
confinement of every candidate writer to the original execution child.
"""
import copy
from pathlib import Path

from framework.adapters import native_cgroup as domain
from framework.adapters.invocation import ProcessExecutor
from framework.adapters.preservation import _targets, unknown_invocation
from framework.adapters.reconciliation import _preservation_receipt
from framework.adapters.store_binding import StoreBinding
from framework.local.storage import canonical, fingerprint, safe_path
from framework.local import handoff
from framework.local.launch_driver import no_links, read_file
from framework.recovery import checkpoint


CLAIMS = (
    'actual-exec-tool-policy-covered',
    'all-candidate-writers-confined-to-original-child',
    'ancestor-cgroup-and-dbus-escape-excluded',
    'inherited-control-fd-escape-excluded',
    'store-records-and-launch-reservation-not-candidate-writable',
    'all-launch-entries-use-original-irreversible-reservation',
    'external-business-effects-excluded',
)
SOURCE_FILES = {
    'native_cgroup.py': Path(domain.__file__),
    'invocation.py': Path(__file__).with_name('invocation.py'),
    'native_service_recovery.py': Path(__file__),
}
REVIEW_KEYS = {'format', 'decision', 'profile', 'store_id',
    'launch_policy_sha256', 'service_generation_sha256',
    'implementation_sha256', 'claims', 'evidence_sha256'}


def require(value):
    if not value:
        raise ValueError('original native service recovery evidence unresolved')


def equal(left, right):
    return canonical(left) == canonical(right)


def pin(value):
    return type(value) is str and domain.HASH.fullmatch(value) is not None


def launch_policy():
    """Fixed SOURCE policy, not an observation or an execution permission.

    The sole placeholder is the original Store-owned workspace. The actual
    argv, config, assignment, reservation and contract are verified later by
    original_registration; no future config hash is invented at startup.
    """
    return dict(format='native-service-recovery-policy/1',
        argv=domain.fixed_argv('/ORIGINAL_STORE_WORKSPACE'), environment=dict(domain.CLI_ENV),
        binaries=dict(domain.BINARY_PINS), python=domain.PYTHON, python_sha256=domain.PYTHON_SHA,
        child_limits={'pids.max':64, 'memory.max':2147483648})


class NativeServiceRecoveryFactory:
    """Trusted startup dependency; no review discovery or self-approval.

    The caller authenticates review_sha256 out of band. A replacement review
    needs explicit trusted reconstruction/rebinding, never automatic adoption.
    Evidence names are relative to the caller's protected retained directory;
    they are references only and are never executable paths or callbacks.
    """
    def __init__(self, *, review_path, review_sha256, evidence_root):
        require(pin(review_sha256))
        self.review_path = no_links(review_path)
        self.evidence_root = no_links(evidence_root, directory=True)
        require(self.review_path.is_absolute() and self.evidence_root.is_absolute())
        self.spec = dict(format='native-service-recovery-factory/1',
            review_path=str(self.review_path), review_sha256=review_sha256,
            evidence_root=str(self.evidence_root))
        self.binding = fingerprint(self.spec)
        self._read_review()

    def _read_review(self):
        require(fingerprint(self.spec) == self.binding)
        raw = read_file(self.review_path, limit=65536)
        require(checkpoint.digest(raw) == self.spec['review_sha256'])
        review = checkpoint.strict_json(raw)
        require(type(review) is dict and set(review) == REVIEW_KEYS
                and review['format'] == 'native-service-recovery-boundary/1'
                and review['decision'] == 'GO_EXACT_NATIVE_EXEC_RECOVERY_BOUNDARY'
                and review['profile'] == 'ubuntu-expense-summary/1'
                and type(review['store_id']) is str and 0 < len(review['store_id']) <= 160
                and review['claims'] == list(CLAIMS))
        for key in ('launch_policy_sha256', 'service_generation_sha256'):
            require(pin(review[key]))
        require(review['launch_policy_sha256'] == fingerprint(launch_policy()))
        sources = review['implementation_sha256']
        require(type(sources) is dict and set(sources) == set(SOURCE_FILES))
        for name, path in SOURCE_FILES.items():
            require(pin(sources[name]) and checkpoint.digest(read_file(path, limit=1048576)) == sources[name])
        refs = review['evidence_sha256']
        require(type(refs) is dict and 1 <= len(refs) <= 32)
        retained = {}
        total = 0
        for name, expected in refs.items():
            require(type(name) is str and len(name) <= 256 and pin(expected))
            checkpoint.relative(name)
            data = read_file(safe_path(self.evidence_root, name), limit=1048576)
            total += len(data)
            require(total <= 16777216 and checkpoint.digest(data) == expected)
            retained[name] = data
        require(read_file(self.review_path, limit=65536) == raw)
        return review, raw, retained

    def for_capture(self, executor, capture_bridge, capture_request, capture_result):
        return NativeServiceRecoveryObserver(self, executor=executor,
            capture_bridge=capture_bridge, capture_request=capture_request,
            capture_result=capture_result)


class NativeServiceRecoveryObserver:
    """Concrete callable for RecoveryController; every call rechecks originals.

    No successful observation is cached. Original review, reservation, capture,
    domain receipts, checkpoint and request must still match on the second read
    performed by RecoveryController. Historical completed reconciliation uses
    that controller's original receipt replay, not a new launch or review.
    """
    def __init__(self, factory, *, executor, capture_bridge, capture_request, capture_result):
        from framework.lite.native_capture import NativeCaptureBridge, validate_observation
        require(type(factory) is NativeServiceRecoveryFactory and type(executor) is ProcessExecutor
                and isinstance(executor.reservations, StoreBinding)
                and type(capture_bridge) is NativeCaptureBridge
                and capture_bridge.root == executor.reservations.store.root)
        validate_observation(dict(format='native-checker-capture/1', spec=capture_bridge.spec,
            attempt=capture_request, result=capture_result))
        require(capture_request is not None and capture_result is not None)
        self.factory, self.executor, self.capture = factory, executor, capture_bridge
        self.request, self.result = copy.deepcopy(capture_request), copy.deepcopy(capture_result)
        # Trusted review/evidence cannot be located in the candidate workspace.
        for path in (factory.review_path, factory.evidence_root):
            require(path != executor.cwd and executor.cwd not in path.parents)
        self._originals()

    def _originals(self):
        from framework.lite.native_capture import DOMAIN_NAMES
        self.capture.replay(request=self.request, result=self.result)
        executor = self.executor
        record = executor.status(invocation_id=self.request['invocation_id'])
        require(record['state'] == 'exited' and type(record['exit_code']) is int and record['exit_code'] == 0)
        source = self.capture._sources(executor, record)
        self.capture._bind_source(self.request, source)
        observed = checkpoint.strict_json(source['observation'])
        require(observed['format'] == 'native-cgroup-observation/2'
                and observed['writer_stop_confirmed'] is False
                and observed['external_effects'] == 'unverified'
                and observed['original_domain_empty'] is True
                and observed['original_domain_removed'] is True)
        registration = observed['registration']
        names = set(DOMAIN_NAMES + domain.SERVICE_FILES)
        require(names <= set(source['domain_raw']))
        review, review_raw, retained = self.factory._read_review()
        bridge = executor.reservations
        require(review['store_id'] == bridge.store_id
                and review['service_generation_sha256'] == fingerprint(registration['service']))
        # _sources -> original_registration independently verifies the original
        # permanent launch_reserved row. It is NOT changed to a made-up
        # terminal reservation, nor inferred from a process exit.
        state, workspace, cp, manifest, path = self.capture._preserved(
            executor, record, self.request, self.result['preservation'])
        require(state['store_id'] == bridge.store_id
                and cp['id'] == self.result['checkpoint_id']
                and workspace['run']['unknown_operations'] == [unknown_invocation(record)])
        artifact = manifest['files']['expense_summary.py']
        require(type(artifact['size']) is int and 0 <= artifact['size'] <= 65536
                and artifact['sha256'] == self.result['artifact_sha256'])
        targets = _targets(state, bridge, record)
        saved = _preservation_receipt(state, targets, record)
        require(saved['operation_id'] == self.request['preservation_operation_id'])
        expected = dict(format='provider-recovery-request/1', store_id=bridge.store_id,
            authority=copy.deepcopy(bridge.authority), selection=copy.deepcopy(bridge.selection),
            invocation_id=record['invocation_id'], binding_sha256=record['binding_sha256'],
            intent_sha256=record['intent_sha256'], contract_sha256=bridge.contract,
            preservation_operation_id=saved['operation_id'], preservation_receipt_sha256=fingerprint(saved),
            checkpoint_id=cp['id'], checkpoint=copy.deepcopy(workspace['checkpoint']),
            unknown_operations=copy.deepcopy(workspace['run']['unknown_operations']))
        return dict(request=expected, source=source, review=review_raw, evidence=retained,
            checkpoint=manifest, path=path, workspace=workspace)

    def __call__(self, request):
        first = self._originals()
        require(equal(request, first['request']))
        # Revalidate actual checkpoint and live workspace, not just the exported
        # artifact. RecoveryController also repeats its own CAS/version checks.
        checkpoint.load_snapshot(first['path'], self.result['checkpoint_manifest_sha256'])
        handoff.check_workspace_snapshot(self.capture.root, first['workspace'], first['checkpoint'])
        second = self._originals()
        for key in ('request', 'source', 'review', 'evidence', 'checkpoint', 'workspace'):
            require(first[key] == second[key])
        self.capture.replay(request=self.request, result=self.result)
        evidence = dict(request_sha256=fingerprint(request), factory_binding=self.factory.binding,
            review_sha256=checkpoint.digest(first['review']),
            retained_sha256={name:checkpoint.digest(raw) for name, raw in first['evidence'].items()},
            capture_request_sha256=fingerprint(self.request), capture_result_sha256=fingerprint(self.result),
            source_receipt_sha256=self.request['source_receipt_sha256'],
            original_domain_sha256=self.request['domain_raw_sha256'],
            original_launch_sha256=self.request['originals_sha256'])
        return dict(format='provider-recovery-observation/1', request_sha256=fingerprint(request),
            writers='sealed_and_stopped', external_effects='confirmed_absent',
            evidence_ref=str(self.factory.review_path), evidence_sha256=fingerprint(evidence))
