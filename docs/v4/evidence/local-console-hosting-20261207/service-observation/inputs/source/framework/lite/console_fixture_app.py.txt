"""Assembled, explicitly synthetic local console for a reviewed Linux domain.

A trusted launcher supplies the entire credentialless serving boundary and fixed
storage/assets. This module neither admits that domain nor deploys a service.
Only a NEW dedicated fixture is initialized; existing/partial installations are
never repaired by creating new plans, decisions or operation identifiers. The
original installation receipt and Store remain authority. Startup inputs are
immutable provenance, not a second task ledger. Browser confirmation is required
for registration, the finite grant and execution. No live provider or engineering
acceptance is supplied. The fixed output need not satisfy a user's arbitrary
criteria; independent quality/acceptance must say so rather than infer success.
"""
import base64
from contextlib import contextmanager
import copy
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import sys
import time

from framework.lite.console_execution import execute_linux_fixture_operation
from framework.lite.console_fixture_launcher import open_fixture_console
from framework.lite.delivery import regular, strict_json
from framework.local.bootstrap import plan, apply, verify_plan
from framework.local.runner import git
from framework.local.storage import canonical, fingerprint, root_path
from framework.local.store import Store

PROJECT = 'local-synthetic-console'
OWNER = 'synthetic-console-owner'
BOOTSTRAP = 'local-synthetic-console'
OUTPUT = 'docs/welcome.md'
CONTENT = 'Welcome to the explicitly bounded synthetic console task.\n'
WORKER_OPERATION = 'synthetic-console:register-worker'
GRANT_OPERATION = 'synthetic-console:finite-document-grant'
DECISION = 'synthetic-owner-decision:one-fixed-document-no-provider'
WORKER = dict(worker_id='synthetic-worker', session_id='synthetic-session',
              actor='synthetic-document-author', path=OUTPUT, content=CONTENT,
              lease_seconds=180, timeout=20)
RESOURCE = dict(
    provider=dict(id='synthetic-provider', adapter='synthetic'),
    host=dict(id='synthetic-host', environment='synthetic-isolated'),
    worker=dict(id=WORKER['worker_id'], principal=WORKER['actor'], role_refs=['role-owner'],
        provider_ref='synthetic-provider', host_ref='synthetic-host', capabilities=['spec'],
        state='available', slots=1, quota='available', authorization_method='synthetic-no-credentials'),
    session=dict(id=WORKER['session_id'], worker_ref=WORKER['worker_id'],
        provider_ref='synthetic-provider', host_ref='synthetic-host', context_ref='synthetic-fixed-document'))


def _read(path):
    return strict_json(regular(path, 1024 * 1024))


def _save_new(path, value):
    """Preserve exact original inputs before effects; never replace a prior file."""
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), 'wb') as stream:
        stream.write(canonical(value) + b'\n')
        stream.flush()
        os.fsync(stream.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _startup(base, created_at, expires_at):
    return dict(format='synthetic-console-startup/1', root_sha256=fingerprint(str(base)),
        project_id=PROJECT, owner=OWNER, bootstrap_id=BOOTSTRAP,
        resource=copy.deepcopy(RESOURCE), fixture=copy.deepcopy(WORKER),
        worker_operation_id=WORKER_OPERATION, authorization_operation_id=GRANT_OPERATION,
        decision_ref=DECISION, created_at=created_at, expires_at=expires_at,
        source='synthetic_fixture', provider_live=False, engineering_accepted=False)


def _fixed_budget_plan(proposed):
    """Only the initial empty fixture payload; reuse original verifier/apply.

    No post-install Store edit or generic budget setter. The available budget
    denotes the explicitly authorized zero-provider fixture, never model quota.
    """
    value = copy.deepcopy(proposed)
    if value['mode'] != 'import' or value['previous'] is not None:
        raise ValueError('new dedicated fixture installation only')
    state = strict_json(base64.b64decode(value['payloads']['.ai-org/state.json'], validate=True))
    project = state['snapshot']['project']
    if (project['id'] != PROJECT or project['owner_principals'] != [OWNER]
            or project['budget'] != 'unknown' or state['revision'] != 0
            or state['operations'] or state['snapshot']['workers'] or state['snapshot']['authorizations']):
        raise ValueError('original empty fixed fixture plan required')
    project['budget'] = 'available'
    raw = canonical(state) + b'\n'
    value['payloads']['.ai-org/state.json'] = base64.b64encode(raw).decode()
    for row in value['files']:
        if row['path'] == '.ai-org/state.json':
            row['sha256'] = hashlib.sha256(raw).hexdigest()
    value['source_sha256'] = fingerprint({p: hashlib.sha256(base64.b64decode(b, validate=True)).hexdigest()
                                         for p, b in value['payloads'].items()})
    value['plan_sha256'] = fingerprint({k: v for k, v in value.items() if k != 'plan_sha256'})
    verify_plan(value, value['plan_sha256'])
    return value


def _initialize(base, fresh):
    """Called only AFTER the real external boundary has entered."""
    if fresh:
        root_path(base.parent)
        base.mkdir(mode=0o700)  # Exclusive: a prior/partial fixture is never overwritten.
        created = datetime.now(timezone.utc).replace(microsecond=0)
        stamp = lambda value: value.strftime('%Y-%m-%dT%H:%M:%SZ')
        startup = _startup(base, stamp(created), stamp(created + timedelta(minutes=15)))
        _save_new(base / 'startup.json', startup)  # Expiry fixed BEFORE every Store effect.
        project = base / 'project'; project.mkdir(mode=0o700)
        (base / 'original-inputs').mkdir(mode=0o700)
        (project / 'docs').mkdir()
        (project / OUTPUT).write_text('Original synthetic welcome\n', encoding='utf-8')
        git(project, 'init', '-q')
        git(project, 'add', '--', OUTPUT)
        git(project, '-c', 'user.name=Synthetic Fixture', '-c', 'user.email=fixture@example.invalid',
            '-c', 'commit.gpgsign=false', 'commit', '-qm', 'Fixed synthetic document baseline')
        proposed = _fixed_budget_plan(plan(project, 'import', PROJECT, OWNER))
        _save_new(base / 'installation-plan.json', proposed)
        apply(project, proposed, proposed['plan_sha256'])
        Store(project).change('register-worker', copy.deepcopy(RESOURCE), OWNER, 0, WORKER_OPERATION)
    else:
        root_path(base)
        startup = _read(base / 'startup.json')
        created = datetime.strptime(startup['created_at'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        expiry = datetime.strptime(startup['expires_at'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        if (expiry - created != timedelta(minutes=15)
                or startup != _startup(base, startup['created_at'], startup['expires_at'])):
            raise ValueError('fixed original startup decision differs; no renewal')
    # Recovery is observation only, including original install and worker receipts.
    project = root_path(base / 'project')
    proposed = _read(base / 'installation-plan.json')
    verify_plan(proposed, proposed['plan_sha256'])
    if proposed['target'] != str(project) or proposed['mode'] != 'import':
        raise ValueError('original installation target differs')
    journal = _read(project / '.ai-org/install-journal.json')
    receipt = _read(project / ('.ai-org/installations/' + proposed['operation_id'] + '.json'))
    if (journal != dict(state='committed', transaction_id=proposed['operation_id'], guide=proposed['guide'])
            or receipt['state'] != 'committed' or receipt['plan_sha256'] != proposed['plan_sha256']):
        raise ValueError('original installation requires reconciliation; no automatic replay')
    observed = Store(project).inspect(); state = observed['state']; snapshot = state['snapshot']
    worker_receipt = state['operations'].get(WORKER_OPERATION)
    if (observed['consistency_errors'] or snapshot['project']['id'] != PROJECT
            or snapshot['project']['owner_principals'] != [OWNER]
            or snapshot['project']['budget'] != 'available'
            or worker_receipt is None or worker_receipt['action'] != 'register-worker'
            or worker_receipt['actor'] != OWNER or worker_receipt['status'] != 'committed'
            or worker_receipt['revision'] != 1 or worker_receipt['result'] != {'worker_id': WORKER['worker_id']}
            or worker_receipt['intent'] != fingerprint(dict(action='register-worker', payload=RESOURCE, actor=OWNER))):
        raise ValueError('original synthetic installation/worker receipt differs')
    for group, field in (('providers', 'provider'), ('hosts', 'host'), ('workers', 'worker'), ('sessions', 'session')):
        if snapshot[group] != [RESOURCE[field]]:
            raise ValueError('fixed synthetic resource metadata differs')
    return startup


class _InitializingBoundary:
    """Delegate actual boundary lifetime, performing setup only after its entry."""
    def __init__(self, boundary, base, fresh):
        self.boundary, self.base, self.fresh = boundary, base, fresh
        self.startup = None

    def __enter__(self):
        self.boundary.__enter__()
        try:
            self.startup = _initialize(self.base, self.fresh)
        except BaseException:
            self.boundary.__exit__(*sys.exc_info())
            raise
        return self

    def __exit__(self, *args):
        self.boundary.__exit__(*args)
        return False


class SyntheticConsoleApp:
    """Trusted app lifecycle; all browser writes remain in the original server."""
    def __init__(self, session, startup, root):
        self._session, self._startup, self._root = session, copy.deepcopy(startup), root
        self._failed = False
        self._configured = False

    def take_url(self):
        return self._session.take_url()  # Secret fragment: caller must not persist/log it.

    def original_provenance(self):
        return self._session.original_provenance()

    def describe(self):
        return self._session.describe()

    def capture_delivery(self, *, handle):
        return self._session.capture_delivery(handle=handle)

    def provide_quality_observation(self, **original):
        return self._session.provide_quality_observation(**original)

    def _synchronize(self):
        if self._failed:
            raise ValueError('app synchronization outcome unresolved; preserve original inputs')
        try:
            described = self._session.describe()
            status = described.get('flow')
            if status is None or status['reconciliation_required'] or status['consistency_error_count']:
                return
            original = self._session.original_provenance()
            inputs = original['inputs']
            if status['registration']['status'] != 'committed':
                return
            # Recompute only the deterministic binding to the ORIGINAL startup
            # decision, never a new time/ID. An existing request must match it.
            draft = inputs['registration']['payload']
            state = Store(self._root).inspect()['state']
            receipt = state['operations'][inputs['registration']['operation_id']]
            request = dict(operation_id=GRANT_OPERATION, expected_revision=receipt['revision'],
                payload=dict(registration_operation_id=inputs['registration']['operation_id'], draft=draft,
                    work_package_sha256=fingerprint(draft['work_package']),
                    work_package_revision=draft['work_package']['revision'], decision_ref=DECISION,
                    expires_at=self._startup['expires_at'], environment_refs=[RESOURCE['host']['id']],
                    confirmed_risk='medium'))
            if inputs['authorization'] is not None and inputs['authorization'] != request:
                raise ValueError('original authorization differs from the finite startup decision')
            if inputs['authorization'] is None:
                self._session.provide_authorization(handle=inputs['handle'], original_request=request)
                # No Store authorization: only the next explicit browser confirm can grant.
            elif (status['authorization']['receipt_status'] == 'committed' and not self._configured
                    and status['authorization']['expires_at'] > datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')):
                execution = original.get('execution')
                if execution is not None and any(not row['observed'] for row in execution['operations']):
                    return  # Rebinding cannot cure an unobserved invocation.
                self._session.enable_fixture_execution(handle=inputs['handle'])
                self._configured = True  # Configure only; never claim/run without browser confirmation.
        except BaseException:
            self._failed = True
            raise

    def serve_once(self, *, timeout_seconds=0.25):
        self._synchronize()
        result = self._session.serve_once(timeout_seconds=timeout_seconds)
        self._synchronize()
        return result

    def serve(self, *, max_requests=256, deadline_seconds=60):
        if (type(max_requests) is not int or not 1 <= max_requests <= 4096
                or type(deadline_seconds) not in (int, float) or not 0 < deadline_seconds <= 3600):
            raise ValueError('bounded app serving interval required')
        deadline = time.monotonic() + deadline_seconds
        polls = 0
        while polls < max_requests and time.monotonic() < deadline:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            if not self.serve_once(timeout_seconds=min(0.25, remaining)):
                break
            polls += 1
        return dict(polls=polls, deadline_reached=time.monotonic() >= deadline)

    def request_stop(self):
        self._session.request_stop()


@contextmanager
def open_synthetic_app(*, base, asset_root, serving_boundary, fresh=False, port=18743):
    """Trusted assembled entry; no browser-supplied root, command or actor.

    ``fresh=True`` explicitly creates one brand-new dedicated fixture. Restart
    uses False, retaining every original decision/receipt/unknown. An incomplete
    initial installation fails closed; it is never interpreted as a new fixture.
    Loopback/Host/Origin/capability policies are the unchanged original server's.
    """
    if (serving_boundary is None or not callable(getattr(serving_boundary, '__enter__', None))
            or not callable(getattr(serving_boundary, '__exit__', None)) or type(fresh) is not bool):
        raise ValueError('actual admitted serving lifetime and explicit recovery mode required')
    if sys.platform != 'linux':
        raise ValueError('assembled fixed Linux fixture only')
    base = Path(base).absolute()
    boundary = _InitializingBoundary(serving_boundary, base, fresh)
    with open_fixture_console(root=base / 'project', project_id=PROJECT, actor=OWNER,
            allowed_paths=[OUTPUT], bootstrap_id=BOOTSTRAP, artifact_root=base / 'original-inputs',
            asset_root=asset_root, port=port, fresh=fresh, serving_boundary=boundary,
            fixture=copy.deepcopy(WORKER), invoke=execute_linux_fixture_operation) as session:
        yield SyntheticConsoleApp(session, boundary.startup, base / 'project')
