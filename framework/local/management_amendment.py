"""Prepare one Lead-reviewed V4 Markdown amendment; never perform any effect.

Inputs are untrusted data. A syntactically pinned review reference is not proof of
an independent review. The existing Lead writer must verify that evidence and
recheck both original HEAD and complete bytes before writing. No Store is used.
"""
from datetime import datetime, timezone
import difflib
import hashlib
import json
import re

PROJECT = 'oowanghuan/ai-coding-template'
LEDGER = 'docs/v4/V4_WORK_PACKAGES.md'
BRANCH = 'v4/coordination-design'
TASK = 'wp303-console-attention'
CHARTER = 'docs/v4/V4_CHARTER.md'
ISSUE = 'https://github.com/' + PROJECT + '/issues/3'
BEGIN = '<!-- v4-continuation-ready:v1 -->'
END = '<!-- /v4-continuation-ready -->'
SHA = re.compile(r'[0-9a-f]{40}\Z')
HASH = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[a-z0-9][a-z0-9-]{0,127}\Z')
TASK_KEYS = {'id', 'wp_id', 'status', 'state', 'owner_role', 'authorization_ref',
             'authorization_expires_at', 'depends_on', 'next_action', 'acceptance',
             'updated_at', 'blocked_reason', 'progress'}
PLAN_KEYS = {'version', 'batch_id', 'scope_ref', 'authorization_ref', 'control',
             'expires_at', 'activation_budget', 'items', 'goal_review'}


class AmendmentError(ValueError):
    """Stable error code only; never echo source content or advice."""
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _require(condition, code):
    if not condition:
        raise AmendmentError(code)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _data(value, limit):
    count = 0
    active = set()
    def copy(v, depth):
        nonlocal count
        count += 1
        _require(depth <= 24 and count <= 30000, 'data_limit')
        if v is None or type(v) in (bool, int):
            _require(type(v) is not int or abs(v) <= 9007199254740991, 'data_type')
            return v
        if type(v) is str:
            _require(len(v) <= 1048576 and not any(0xD800 <= ord(c) <= 0xDFFF for c in v), 'data_type')
            return v
        _require(type(v) in (dict, list) and id(v) not in active, 'data_type')
        active.add(id(v))
        if type(v) is list:
            _require(len(v) <= 256, 'data_limit')
            result = [copy(x, depth + 1) for x in v]
        else:
            _require(len(v) <= 256 and all(type(k) is str and len(k) <= 256 and not any(0xD800 <= ord(c) <= 0xDFFF for c in k) and k not in ('__proto__', 'constructor', 'prototype') for k in v), 'data_type')
            result = {k: copy(x, depth + 1) for k, x in v.items()}
        active.remove(id(v))
        return result
    result = copy(value, 0)
    _require(len(_canonical(result)) <= limit, 'data_limit')
    return result


def _keys(value, keys, code):
    _require(type(value) is dict and set(value) == set(keys), code)


def _text(value, limit=16384):
    return (type(value) is str and 0 < len(value.encode('utf-16-le')) // 2 <= limit
            and bool(value.strip()) and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', value))


def _time(value):
    _require(type(value) is str and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)', value) is not None, 'invalid_time')
    if not value.endswith('Z'):
        hours, minutes = int(value[-5:-3]), int(value[-2:])
        _require(hours <= 14 and minutes <= 59 and (hours != 14 or minutes == 0), 'invalid_time')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise AmendmentError('invalid_time') from None
    _require(2000 <= parsed.year <= 2200 and abs(parsed.utcoffset().total_seconds()) <= 14 * 3600, 'invalid_time')
    return parsed.astimezone(timezone.utc)


def _reference(value):
    if type(value) is not str or len(value) > 2048:
        return False
    if re.fullmatch(r'https://github\.com/oowanghuan/ai-coding-template/issues/(?:3|15|16)(?:#issuecomment-\d+)?', value):
        return True
    if not re.match(r'^(?:docs|framework|apps|tests|scripts|schemas|adapters|templates)/', value):
        return False
    return (not re.search(r'[\\%\s?\x00-\x1f]', value) and value.count('#') <= 1
            and all(part not in ('', '.', '..') for part in value.split('#')[0].split('/'))
            and all(c.isalnum() or c in '_./#-' for c in value))


def _advice(value, limit):
    _require(_text(value, limit) and value == value.strip(), 'invalid_advice')
    # Prevent adding a forged role/comment record even inside the escaped note.
    _require('<!--' not in value and '-->' not in value and
             re.search(r'\[(?:Owner|Advisor|Project Lead)\s*·', value, re.I) is None,
             'role_or_marker_in_advice')
    return value


def _pairs(rows):
    result = {}
    for key, value in rows:
        _require(key not in result, 'duplicate_json_key')
        result[key] = value
    return result


def _task_basis(items):
    rows = []
    for task in sorted(items, key=lambda row: row['id']):
        row = {key: task[key] for key in ('id', 'wp_id', 'status', 'state', 'owner_role', 'authorization_ref', 'authorization_expires_at')}
        row['depends_on'] = sorted(task['depends_on'])
        row['evidence_refs'] = sorted(set(task['progress']['evidence_refs']))
        rows.append(row)
    return _sha(_canonical(rows))


def _validate_plan(plan, observed):
    _keys(plan, PLAN_KEYS, 'plan_schema')
    _require(type(plan['version']) is int and plan['version'] == 2 and plan['batch_id'] == 'm5-issue15-lite'
             and plan['scope_ref'] == 'OD-09+OD-10' and plan['authorization_ref'] == 'owner-20261203-issue15-lite'
             and plan['control'] in ('running', 'paused', 'blocked', 'completed')
             and plan['activation_budget'] is None, 'plan_schema')
    if plan['expires_at'] is not None:
        _time(plan['expires_at'])
    items = plan['items']
    _require(type(items) is list and len(items) == 32, 'task_count')
    ids = set()
    for task in items:
        _keys(task, TASK_KEYS, 'task_schema')
        _require(type(task['id']) is str and ID.fullmatch(task['id']) and task['id'] not in ids, 'task_identity')
        ids.add(task['id'])
        _require(task['wp_id'] in ('WP-004', 'WP-301', 'WP-302', 'WP-303')
                 and task['status'] in ('ready', 'blocked', 'done')
                 and task['state'] in ('planned', 'ready', 'in_progress', 'submitted', 'in_review', 'accepted', 'closed', 'blocked', 'paused', 'cancelled'), 'task_schema')
        _require((task['status'] != 'ready' or task['state'] in ('ready', 'in_progress'))
                 and (task['status'] != 'done' or task['state'] in ('accepted', 'closed')), 'task_state_conflict')
        _require(_text(task['owner_role'], 256) and task['authorization_ref'] in ('OD-09', 'OD-10')
                 and (task['wp_id'] != 'WP-004' or task['authorization_ref'] == 'OD-10'), 'task_authority')
        if task['authorization_expires_at'] is not None:
            _time(task['authorization_expires_at'])
        _require(_text(task['next_action']) and _time(task['updated_at']) <= observed, 'task_time_or_action')
        _require(type(task['blocked_reason']) is str and (task['status'] != 'blocked' or _text(task['blocked_reason'])), 'task_blocker')
        for key in ('acceptance', 'depends_on'):
            _require(type(task[key]) is list and len(task[key]) <= 256 and all(type(x) is str for x in task[key]), 'task_schema')
        _require(bool(task['acceptance']) and all(_text(x) for x in task['acceptance']), 'task_acceptance')
        _require(len(task['depends_on']) <= 32 and len(set(task['depends_on'])) == len(task['depends_on']), 'task_dependency')
        _keys(task['progress'], {'checkpoint', 'milestone', 'evidence_refs'}, 'task_progress')
        _require(_text(task['progress']['checkpoint'], 256) and _text(task['progress']['milestone']), 'task_progress')
        refs = task['progress']['evidence_refs']
        _require(type(refs) is list and len(refs) <= 256 and all(_reference(x) for x in refs), 'task_evidence')
    by_id = {row['id']: row for row in items}
    visiting, visited = set(), set()
    def visit(identifier):
        _require(identifier not in visiting, 'dependency_cycle')
        if identifier in visited:
            return
        visiting.add(identifier)
        for dependency in by_id[identifier]['depends_on']:
            _require(dependency in ids and dependency != identifier, 'task_dependency')
            visit(dependency)
        visiting.remove(identifier)
        visited.add(identifier)
    for identifier in ids:
        visit(identifier)
    _require(TASK in by_id and by_id[TASK]['wp_id'] == 'WP-303', 'fixed_task_required')
    goal = plan['goal_review']
    _keys(goal, {'version', 'acceptance_ref', 'task_basis_sha256', 'assessment', 'evidence_refs', 'alternatives_ref', 'gaps'}, 'goal_schema')
    _require(type(goal['version']) is int and goal['version'] == 1 and goal['acceptance_ref'] == 'docs/v4/V4_ACCEPTANCE_PLAN.md'
             and goal['assessment'] in ('incomplete', 'complete') and goal['task_basis_sha256'] == _task_basis(items), 'goal_basis')
    _require(type(goal['evidence_refs']) is list and all(_reference(x) for x in goal['evidence_refs']) and _reference(goal['alternatives_ref']), 'goal_references')
    _require(type(goal['gaps']) is list and len(goal['gaps']) <= 32, 'goal_schema')
    gap_ids = set()
    for gap in goal['gaps']:
        _keys(gap, {'id', 'wp_id', 'criterion_ref', 'kind', 'evidence_refs', 'owner_role', 'minimum_unblock', 'owner_decision_required', 'next_check', 'task_ids'}, 'goal_gap')
        _require(type(gap['id']) is str and ID.fullmatch(gap['id']) and gap['id'] not in gap_ids, 'goal_gap')
        gap_ids.add(gap['id'])
        _require(all(_text(gap[key], maximum) for key, maximum in [('wp_id', 32), ('criterion_ref', 512), ('kind', 64), ('owner_role', 256), ('minimum_unblock', 16384)])
                 and type(gap['owner_decision_required']) is bool, 'goal_gap')
        _keys(gap['next_check'], {'condition', 'not_before'}, 'goal_gap')
        _require(_text(gap['next_check']['condition']), 'goal_gap')
        if gap['next_check']['not_before'] is not None:
            _time(gap['next_check']['not_before'])
        _require(type(gap['task_ids']) is list and 0 < len(gap['task_ids']) <= 32 and all(type(x) is str and x in ids for x in gap['task_ids'])
                 and len(set(gap['task_ids'])) == len(gap['task_ids']), 'goal_gap')
        _require(type(gap['evidence_refs']) is list and all(_reference(x) for x in gap['evidence_refs']), 'goal_gap')
    _require((goal['assessment'] != 'incomplete' or bool(goal['gaps']))
             and (goal['assessment'] != 'complete' or (not goal['gaps'] and all(t['status'] == 'done' for t in items)))
             and (plan['control'] != 'completed' or all(t['status'] == 'done' for t in items)), 'goal_completion_conflict')
    return by_id[TASK]


def _proposal(task, revision, digest, p, at):
    _require(type(p) is dict and type(p.get('subject')) is dict and type(p.get('proposed')) is dict, 'proposal_schema')
    prepared = _time(p.get('preparedAt'))
    observed = _time(p['subject'].get('sourceObservedAt'))
    _require(observed <= prepared <= at and (prepared - observed).total_seconds() <= 86400 and (at - observed).total_seconds() <= 86400, 'proposal_time')
    _keys(p['proposed'], {'goalContribution', 'responsibilitySuggestion', 'acceptanceAdditions'}, 'proposal_schema')
    advice = p['proposed']
    _advice(advice['goalContribution'], 2048)
    _advice(advice['responsibilitySuggestion'], 512)
    additions = advice['acceptanceAdditions']
    _require(type(additions) is list and len(additions) <= 8, 'proposal_schema')
    for value in additions:
        _advice(value, 1024)
    _require(len(set(additions)) == len(additions), 'duplicate_addition')
    prefix = 'https://github.com/' + PROJECT + '/blob/' + revision + '/'
    original = {'id': task['id'], 'wpId': task['wp_id'], 'status': task['status'], 'state': task['state'], 'ownerRole': task['owner_role'],
                'authorization': {'reference': task['authorization_ref'], 'expiresAt': task['authorization_expires_at']},
                'dependencies': task['depends_on'], 'acceptance': task['acceptance'], 'nextAction': task['next_action'],
                'blockedReason': task['blocked_reason'] if task['blocked_reason'].strip() else None, 'updatedAt': task['updated_at'],
                'progress': {'checkpoint': task['progress']['checkpoint'], 'milestone': task['progress']['milestone'], 'evidenceRefs': task['progress']['evidence_refs']}}
    expected = {
        'format': 'v4-management-proposal/1', 'status': 'draft', 'submissionStatus': 'not_submitted', 'preparedAt': p['preparedAt'],
        'registered': False, 'assigned': False, 'accepted': False, 'executionAuthorized': False, 'authorityWritten': False, 'providerLive': False,
        'subject': {'project': PROJECT, 'taskId': TASK, 'wpId': 'WP-303', 'sourceRevision': revision, 'ledgerSha256': digest, 'sourceUrl': prefix + LEDGER,
                    'sourceObservedAt': p['subject']['sourceObservedAt'], 'sourceBinding': 'caller_supplied_frozen_snapshot_not_independently_verified', 'originalTask': original},
        'goalReference': {'kind': 'proposed_document_reference', 'path': CHARTER, 'revision': revision, 'href': prefix + CHARTER,
                          'relationship': 'proposed_not_registered', 'scope': 'V4 engineering resource pool; no cross-project Runtime scope expansion'},
        'proposed': advice,
        'registration': {'status': 'not_submitted', 'mode': 'lead_review_existing_task', 'taskLedger': LEDGER, 'taskLedgerUrl': prefix + LEDGER,
                         'eventLedger': ISSUE, 'nextAction': 'Project Lead reconciles this exact source revision, original task and existing decisions before an original-ledger amendment; export is not submission.'}}
    _require(_canonical(expected) == _canonical(p), 'proposal_current_mismatch')
    return advice


def _value_span(text, wanted):
    """Locate one already validated JSON value without serializing other rows."""
    decoder = json.JSONDecoder()
    found = []
    def whitespace(at):
        while at < len(text) and text[at] in ' \t\r\n':
            at += 1
        return at
    def visit(at, path):
        at = whitespace(at)
        start = at
        if text[at] == '{':
            at = whitespace(at + 1)
            while text[at] != '}':
                key, at = decoder.raw_decode(text, at)
                at = whitespace(at)
                _require(text[at] == ':', 'json_span')
                at = whitespace(visit(at + 1, path + (key,)))
                if text[at] != ',':
                    break
                at = whitespace(at + 1)
            _require(text[at] == '}', 'json_span')
            at += 1
        elif text[at] == '[':
            at = whitespace(at + 1)
            index = 0
            while text[at] != ']':
                at = whitespace(visit(at, path + (index,)))
                index += 1
                if text[at] != ',':
                    break
                at = whitespace(at + 1)
            _require(text[at] == ']', 'json_span')
            at += 1
        else:
            _, at = decoder.raw_decode(text, at)
        if path == wanted:
            found.append((start, at))
        return at
    _require(whitespace(visit(0, ())) == len(text) and len(found) == 1, 'json_span')
    return found[0]


def _quoted(value):
    text = json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2)
    for char, escaped in [('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026'), ('`', '\\u0060')]:
        text = text.replace(char, escaped)
    return '\n'.join('    ' + line for line in text.splitlines())


def prepare_amendment(current_ledger, current_revision, proposal, reviewed_selection, now):
    """Return bytes/diff/CAS for one pending amendment, not permission to apply it.

    proposal_sha256 and selection_sha256 mean canonical sorted-key UTF-8 JSON
    hashes. They do not claim to hash the browser download's original raw bytes.
    Historical proposals from a different revision/full ledger are rejected.
    """
    _require(type(current_ledger) is bytes and 0 < len(current_ledger) <= 1048576, 'ledger_size')
    _require(type(current_revision) is str and SHA.fullmatch(current_revision), 'revision')
    at = _time(now)
    p = _data(proposal, 65536)
    selection = _data(reviewed_selection, 8192)
    proposal_hash, selection_hash, before_hash = _sha(_canonical(p)), _sha(_canonical(selection)), _sha(current_ledger)
    try:
        text = current_ledger.decode('utf-8')
    except UnicodeDecodeError:
        raise AmendmentError('ledger_encoding') from None
    _require(not re.search(r'<!-- v4-management-amendment:[0-9a-f]{64} proposal:' + proposal_hash + r' selection:[0-9a-f]{64} -->', text), 'already_applied')
    _require(text.count(BEGIN) == 1 and text.count(END) == 1, 'fragment_count')
    start, end = text.index(BEGIN), text.index(END)
    _require(start < end and re.search(r'^#{2,3} 16\.', text[:start], re.M) is not None, 'ledger_section')
    interior_start = start + len(BEGIN)
    match = re.fullmatch(r'\s*```json\s*([\s\S]*?)\s*```\s*', text[interior_start:end])
    _require(match is not None, 'fragment_fence')
    body = match.group(1)
    try:
        decoded = json.loads(body, object_pairs_hook=_pairs, parse_constant=lambda _: (_ for _ in ()).throw(AmendmentError('json_constant')))
        plan = _data(decoded, 524288)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, AmendmentError):
            raise
        raise AmendmentError('ledger_json') from None
    _require(type(p) is dict and type(p.get('subject')) is dict, 'proposal_schema')
    _require(p['subject'].get('sourceRevision') == current_revision and p['subject'].get('ledgerSha256') == before_hash, 'stale_source')
    task = _validate_plan(plan, _time(p['subject'].get('sourceObservedAt')))
    advice = _proposal(task, current_revision, before_hash, p, at)
    _keys(selection, {'format', 'task_id', 'current_revision', 'current_ledger_sha256', 'proposal_sha256', 'review_ref', 'goal_contribution', 'responsibility_advice', 'acceptance_indices'}, 'selection_schema')
    _require(selection['format'] == 'v4-management-selection/1' and selection['task_id'] == TASK and selection['current_revision'] == current_revision
             and selection['current_ledger_sha256'] == before_hash and selection['proposal_sha256'] == proposal_hash, 'selection_binding')
    _require(type(selection['review_ref']) is str and re.fullmatch(re.escape(ISSUE) + r'#issuecomment-[1-9][0-9]{0,19}', selection['review_ref']) is not None, 'review_reference')
    _require(type(selection['goal_contribution']) is bool and type(selection['responsibility_advice']) is bool, 'selection_type')
    indices = selection['acceptance_indices']
    _require(type(indices) is list and len(indices) <= 8 and all(type(i) is int and 0 <= i < len(advice['acceptanceAdditions']) for i in indices)
             and indices == sorted(set(indices)), 'selection_indices')
    _require(selection['goal_contribution'] or selection['responsibility_advice'] or bool(indices), 'empty_selection')
    additions = [advice['acceptanceAdditions'][i] for i in indices]
    _require(not additions or (task['status'] == 'ready' and task['state'] == 'in_progress'), 'acceptance_state_not_open')
    _require(all(value not in task['acceptance'] for value in additions), 'acceptance_already_present')
    amended_body = body
    if additions:
        index = next(i for i, row in enumerate(plan['items']) if row['id'] == TASK)
        left, right = _value_span(body, ('items', index, 'acceptance'))
        amended_body = body[:left] + json.dumps(task['acceptance'] + additions, ensure_ascii=False, indent=2) + body[right:]
    amended_plan = json.loads(amended_body, object_pairs_hook=_pairs)
    amended_task = _validate_plan(amended_plan, _time(p['subject']['sourceObservedAt']))
    _require(amended_plan['goal_review']['task_basis_sha256'] == _task_basis(amended_plan['items']), 'goal_basis')
    binding = {'project': PROJECT, 'task_id': TASK, 'current_revision': current_revision, 'current_ledger_sha256': before_hash,
               'proposal_sha256': proposal_hash, 'selection_sha256': selection_hash}
    amendment_hash = _sha(_canonical(binding))
    marker = '<!-- v4-management-amendment:' + amendment_hash + ' proposal:' + proposal_hash + ' selection:' + selection_hash + ' -->'
    note_data = {'format': 'v4-management-reviewed-suggestion/1', **binding, 'review_ref': selection['review_ref'],
                 'external_review_verified': False, 'status': 'pending_registration', 'assigned': False, 'accepted': False,
                 'execution_authorized': False, 'goal_contribution': advice['goalContribution'] if selection['goal_contribution'] else None,
                 'goal_reference': p['goalReference'] if selection['goal_contribution'] else None,
                 'responsibility_advice': advice['responsibilitySuggestion'] if selection['responsibility_advice'] else None,
                 'original_owner_role': task['owner_role'], 'acceptance_additions': additions,
                 'notice': '仅记录经外供选择的待核对建议；review_ref 需外部核验。不是任务分派、授权或验收，不证明已经写入。'}
    note = '\n### 原任务建议登记准备（待 Lead 核对，未赋权）\n\n' + marker + '\n\n' + _quoted(note_data) + '\n\n'
    body_start = interior_start + match.start(1)
    body_end = interior_start + match.end(1)
    amended_text = text[:start] + note + text[start:body_start] + amended_body + text[body_end:]
    amended = amended_text.encode('utf-8')
    _require(len(amended) <= 1114112, 'amended_size')
    difference = ''.join(difflib.unified_diff(text.splitlines(keepends=True), amended_text.splitlines(keepends=True), fromfile='a/' + LEDGER, tofile='b/' + LEDGER))
    return {'format': 'v4-management-amendment/1', 'status': 'prepared', 'write_status': 'not_written',
            'registered': False, 'assigned': False, 'accepted': False, 'execution_authorized': False, 'authority_written': False,
            'external_review_verified': False, 'source_observation_verified': False, 'amended_ledger': amended, 'unified_diff': difference, 'marker': marker,
            'before_task': _data(task, 65536), 'after_task': _data(amended_task, 65536),
            'before': {'revision': current_revision, 'ledger_sha256': before_hash, 'task_sha256': _sha(_canonical(task))},
            'after': {'ledger_sha256': _sha(amended), 'task_sha256': _sha(_canonical(amended_task))},
            'bindings': {**binding, 'review_ref': selection['review_ref'], 'hash_scheme': 'canonical-json-sortkeys-utf8-sha256'},
            'readback_expectation': {'repository': PROJECT, 'branch': BRANCH, 'ledger_path': LEDGER, 'issue_url': ISSUE,
                                     'base_revision': current_revision, 'before_ledger_sha256': before_hash, 'after_ledger_sha256': _sha(amended),
                                     'proposal_sha256': proposal_hash, 'selection_sha256': selection_hash, 'review_ref': selection['review_ref'],
                                     'hash_scheme': 'canonical-json-sortkeys-utf8-sha256', 'marker': marker,
                                     'expected_parent_revision': current_revision, 'actual_parent_revision': None, 'actual_remote_head': None,
                                     'actual_comment_body_sha256': None, 'actual_comment_readback_sha256': None,
                                     'actual_ledger_readback_sha256': None,
                                     'actual_commit': None, 'actual_comment_id': None, 'published': False, 'verified': False},
            'cas': {'expected_revision': current_revision, 'expected_ledger_sha256': before_hash, 'recheck_before_write': True,
                    'external_review_required': True, 'unknown_operation_requires_reconciliation': True},
            'task_changes': {'acceptance_appended': additions, 'goal_or_owner_assignment_changed': False,
                             'task_basis_sha256_changed': False}, 'pending_note': note_data}
