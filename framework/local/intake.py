"""Authority-read-only document drafting over an already installed Lite project.

The result is a proposal, never a second task ledger or execution capability.
It deliberately does not infer a low risk classification from a file extension.
"""
import copy
import hashlib
from pathlib import Path
import re

from framework.core.protocol import MINIMUM, load_json, validate
from framework.local.runner import git
from framework.local.storage import fingerprint, root_path, safe_path
from framework.local.store import Store, now

ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN_NAMES = {'agents.md', 'claude.md', 'skill.md', 'bootstrap.md'}


def text(value, name):
    if not isinstance(value, str) or not value.strip() or len(value) > 2048 or '\x00' in value:
        raise ValueError('invalid ' + name)
    return value.strip()


def request_checked(request, *, task_profile=None):
    if task_profile is not None:
        from framework.lite.native_task import PROFILE, checked
        if task_profile != PROFILE: raise ValueError("unsupported trusted task profile")
        return checked(request)
    if not isinstance(request, dict) or set(request) != {'goal', 'allowed_paths', 'acceptance'}:
        raise ValueError('exact goal, allowed_paths and acceptance fields required')
    goal = text(request['goal'], 'goal')
    paths = request['allowed_paths']
    if not isinstance(paths, list) or not 1 <= len(paths) <= 16 or any(not isinstance(p, str) for p in paths):
        raise ValueError('one to sixteen literal document paths required')
    if len(set(paths)) != len(paths):
        raise ValueError('duplicate paths')
    for path in paths:
        parts = path.split('/')
        if (len(path) > 240 or not re.fullmatch(r'docs/[A-Za-z0-9][A-Za-z0-9._/-]*\.(?:md|txt|rst)', path)
                or any(p in ('', '.', '..') or p.startswith('.') for p in parts)
                or parts[-1].lower() in FORBIDDEN_NAMES):
            raise ValueError('only literal docs text files; rules, configuration and directory scopes excluded')
    acceptance = request['acceptance']
    if not isinstance(acceptance, dict) or set(acceptance) != {'positive', 'negative'}:
        raise ValueError('acceptance requires positive and negative criteria')
    criteria = {}
    for key in ('positive', 'negative'):
        values = acceptance[key]
        if not isinstance(values, list) or not 1 <= len(values) <= 16:
            raise ValueError('one to sixteen ' + key + ' criteria required')
        criteria[key] = [text(value, key + ' criterion') for value in values]
        if len(set(criteria[key])) != len(criteria[key]):
            raise ValueError('duplicate criteria')
    return dict(goal=goal, allowed_paths=sorted(paths), acceptance=criteria)


def plan_document_task(root, request, *, task_profile=None):
    """Generate a protocol-valid planned WP without changing existing authority.

    Only existing V4 installations are supported. The caller must subsequently
    review risk, register the proposal and use the normal explicit authorization
    path; neither a generated ID nor an existing project budget grants rights.
    """
    request = request_checked(request, task_profile=task_profile)
    root = root_path(root)
    lock_existed = safe_path(root, '.ai-org/lock').exists()
    store = Store(root)
    observed = store.inspect()
    if observed['consistency_errors']:
        raise ValueError('existing project authority is inconsistent')
    state = observed['state']
    snapshot = state['snapshot']
    if snapshot['project']['profile'] != 'lite':
        raise ValueError('this entry drafts only Lite documentation tasks')
    if not any(role['id'] == 'role-owner' for role in snapshot['roles']):
        raise ValueError('installed owner role missing; do not invent project roles')
    journal = load_json(safe_path(root, '.ai-org/install-journal.json'))
    if journal['state'] != 'committed':
        raise ValueError('known completed project installation required')
    guide = safe_path(root, journal['guide'])
    if not guide.is_file() or guide.stat().st_nlink != 1 or guide.stat().st_size > 1024 * 1024:
        raise ValueError('unsafe or missing installed guide')
    guide_hash = hashlib.sha256(guide.read_bytes()).hexdigest()
    references = [ref for wp in snapshot['work_packages'] for ref in wp['spec_refs']
                  if ref['path'] == journal['guide'] and ref['sha256'] == guide_hash]
    if not references or any(ref != references[0] for ref in references):
        raise ValueError('installed guide version is not pinned by the current authority')
    baseline = git(root, 'rev-parse', '--verify', 'HEAD').decode().strip()
    if git(root, 'rev-parse', '--show-toplevel').decode().strip() != str(root):
        raise ValueError('root must be the actual Git project root')
    if not re.fullmatch(r'[0-9a-f]{40}', baseline):
        raise ValueError('known Git baseline required')
    scope = []
    for relative in request['allowed_paths']:
        path = safe_path(root, relative)
        if any(parent.exists() and not parent.is_dir() for parent in path.parents if parent != root):
            raise ValueError('scope parent is not a directory')
        if path.exists():
            info = path.stat()
            if not path.is_file() or info.st_nlink != 1 or info.st_mode & 0o111 or info.st_size > 1024 * 1024:
                raise ValueError('scope must contain only bounded nonexecutable single-link files')
            scope.append(dict(path=relative, exists=True, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), mode=info.st_mode & 0o777))
        else:
            scope.append(dict(path=relative, exists=False, sha256=None, mode=None))
    context = dict(project_id=snapshot['project']['id'], authority_revision=state['revision'],
                   authority_sha256=fingerprint(state), baseline_sha=baseline,
                   guide=references[0], scope=scope)
    identity = fingerprint(dict(request=request, context=context))[:20]
    wp = copy.deepcopy(load_json(ROOT / 'templates/project/planned.json')['work_packages'][0])
    # A changed template is a new policy/input, never an implicit capability.
    pristine = dict(authorization_ref=None, implementer=None, reviewer=None, acceptor=None,
                    assignment_ref=None, checkpoint_ref=None, submitted_sha=None,
                    inputs=[], external_effects=[], handoff_refs=[], evidence_refs=[], review_refs=[],
                    dependencies=[], revision=0, kind='spec', state='planned', risk='medium')
    pending = dict(status='pending', subject_sha=None, evidence_refs=[], signer=None, reason=None)
    if (any(wp.get(field) != value for field, value in pristine.items())
            or set(wp.get('required_milestones', [])) != MINIMUM['spec']
            or wp.get('milestones') != {name: pending for name in MINIMUM['spec']}):
        raise ValueError('draft template contains authority, delivery or changed policy claims')
    wp.update(id='WP-DOC-' + identity, project_id=context['project_id'], title=request['goal'][:160],
              objective=request['goal'], deliverables=request['allowed_paths'],
              goal_refs=['GOAL-' + identity], requirement_refs=['REQ-' + identity],
              baseline_sha=baseline, spec_refs=[copy.deepcopy(references[0])],
              allowed_paths=request['allowed_paths'], positive_criteria=request['acceptance']['positive'],
              negative_criteria=request['acceptance']['negative'], merger=None,
              risk='medium', test_strategy='Proposed git diff --check plus review of explicit acceptance criteria; not run',
              blocking_conditions=['Risk classification and execution authorization have not been confirmed'])
    if task_profile is not None:
        wp.update(id='WP-NATIVE-' + identity, kind='code', required_milestones=sorted(MINIMUM['code']),
                  milestones={name: copy.deepcopy(pending) for name in MINIMUM['code']},
                  test_strategy='Fixed external expense-summary oracle; not executed')
    if any(existing['id'] == wp['id'] for existing in snapshot['work_packages']):
        raise ValueError('task identity already registered; inspect the existing task')
    trial = copy.deepcopy(snapshot)
    trial['work_packages'].append(wp)
    errors = validate(trial, now())
    if errors:
        raise ValueError('generated task violates existing protocol: ' + '; '.join(errors))
    if store.inspect()['state'] != state or git(root, 'rev-parse', '--verify', 'HEAD').decode().strip() != baseline:
        raise ValueError('project authority or baseline changed while drafting; inspect again')
    if load_json(safe_path(root, '.ai-org/install-journal.json')) != journal:
        raise ValueError('installation journal changed while drafting; inspect again')
    guide = safe_path(root, journal['guide'])
    if (not guide.is_file() or guide.stat().st_nlink != 1 or guide.stat().st_size > 1024 * 1024
            or hashlib.sha256(guide.read_bytes()).hexdigest() != guide_hash):
        raise ValueError('installed guide changed while drafting; inspect again')
    for item in scope:
        path = safe_path(root, item['path'])
        if any(parent.exists() and not parent.is_dir() for parent in path.parents if parent != root):
            raise ValueError('scope parent changed while drafting; inspect again')
        if path.exists() != item['exists'] or (path.exists() and (
                not path.is_file() or path.stat().st_nlink != 1 or
                path.stat().st_size > 1024 * 1024 or
                path.stat().st_mode & 0o777 != item['mode'] or
                hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256'])):
            raise ValueError('scope changed while drafting; inspect again')
    return dict(**({'task_profile': task_profile} if task_profile else {}), format='lite-task-draft/1', request=request, context=context, work_package=wp,
                proposed_checks=[dict(argv=['git', 'diff', '--check'], basis='existing Git baseline', status='not_run',
                                      coverage='tracked diff only; new file contents require separate acceptance review'),
                                 dict(kind='acceptance-review', basis='user criteria', status='not_run')],
                test_results=None, risk_assessment='unconfirmed', execution_authorized=False,
                registered=False, provider_live=False, authority_written=False,
                operational_files_created=[] if lock_existed else ['.ai-org/lock'],
                next_action='Review draft classification; this entry does not implement task registration or execution')
