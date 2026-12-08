"""Pure fixed-task Git/publication observation checks, never an authenticated receipt.

No filesystem, network, process, Store or writer API. Raw Git objects and raw
HTTP/journal captures can establish internal consistency only. Their authenticity,
complete collection and before-effects origin require the existing trusted Lead
capture workflow. Never infer permission or an actual operation from this result.
"""
import hashlib
import json
import re

from . import management_amendment as amendment

PROJECT, LEDGER, TASK, BRANCH = amendment.PROJECT, amendment.LEDGER, amendment.TASK, amendment.BRANCH
ISSUE = amendment.ISSUE
API = 'https://api.github.com/repos/' + PROJECT
BIND_BEGIN = '<!-- v4-management-registration:v1 -->'
BIND_END = '<!-- /v4-management-registration -->'
IDENTITY = re.compile(r'publication-[a-z0-9][a-z0-9-]{0,159}\.json\Z')
FALSE_FLAGS = {'registered': False, 'assigned': False, 'accepted': False,
               'execution_authorized': False, 'authority_written': False,
               'source_authenticity_verified': False, 'review_authenticity_verified': False,
               'transport_authenticity_verified': False, 'complete_history_verified': False}


def _need(condition, code):
    amendment._require(condition, code)


def _raw(value, maximum, code):
    _need(type(value) is bytes and 0 < len(value) <= maximum, code)
    return value


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _oid(kind, raw):
    return hashlib.sha1(kind.encode('ascii') + b' ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def _json(raw, maximum):
    _raw(raw, maximum, 'capture_size')
    try:
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=amendment._pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(amendment.AmendmentError('capture_json')))
    except (ValueError, UnicodeError, RecursionError) as exc:
        if isinstance(exc, amendment.AmendmentError):
            raise
        raise amendment.AmendmentError('capture_json') from None
    nodes = 0
    def bound(v, depth):
        nonlocal nodes
        nodes += 1
        _need(nodes <= 250000 and depth <= 24, 'capture_limit')
        if type(v) is dict:
            _need(len(v) <= 256, 'capture_limit')
            for k, x in v.items():
                _need(type(k) is str and len(k) <= 256, 'capture_json')
                bound(x, depth + 1)
        elif type(v) is list:
            _need(len(v) <= 1000, 'capture_limit')
            for x in v:
                bound(x, depth + 1)
        elif type(v) is str:
            _need(len(v) <= 262144 and not any(0xD800 <= ord(c) <= 0xDFFF for c in v), 'capture_json')
        else:
            _need(v is None or type(v) in (bool, int), 'capture_json')
    bound(value, 0)
    return value


def _commit(raw, expected_oid, parent=None):
    _raw(raw, 131072, 'commit_size')
    _need(type(expected_oid) is str and amendment.SHA.fullmatch(expected_oid)
          and _oid('commit', raw) == expected_oid, 'commit_oid')
    try:
        header, message = raw.decode('utf-8').split('\n\n', 1)
    except (UnicodeError, ValueError):
        raise amendment.AmendmentError('commit_shape') from None
    headers = {}
    for line in header.split('\n'):
        _need(not line.startswith(' ') and ' ' in line, 'unsupported_commit_header')
        key, value = line.split(' ', 1)
        _need(key in ('tree', 'parent', 'author', 'committer') and key not in headers, 'unsupported_commit_header')
        headers[key] = value
    _need(set(headers) in ({'tree', 'author', 'committer'}, {'tree', 'parent', 'author', 'committer'})
          and amendment.SHA.fullmatch(headers['tree']) and message.strip(), 'commit_shape')
    if 'parent' in headers:
        _need(amendment.SHA.fullmatch(headers['parent']), 'commit_parent')
    if parent is not None:
        _need(headers.get('parent') == parent, 'commit_parent')
    for key in ('author', 'committer'):
        _need(re.fullmatch(r'[^\n<>]+ <[^\n<>]+> [0-9]{1,12} [+-][0-9]{4}', headers[key]) is not None, 'commit_identity')
    return headers['tree']


def _tree(raw, expected_oid):
    _raw(raw, 262144, 'tree_size')
    _need(_oid('tree', raw) == expected_oid, 'tree_oid')
    rows = {}
    at = 0
    while at < len(raw):
        space = raw.find(b' ', at)
        nul = raw.find(b'\0', space + 1)
        _need(space > at and nul > space + 1 and nul + 21 <= len(raw), 'tree_shape')
        mode, name, oid = raw[at:space], raw[space + 1:nul], raw[nul + 1:nul + 21].hex()
        _need(mode in (b'40000', b'100644', b'100755', b'120000', b'160000')
              and name not in rows and b'/' not in name and name not in (b'.', b'..')
              and len(name) <= 255, 'tree_shape')
        rows[name] = (mode, oid)
        _need(len(rows) <= 4096, 'tree_limit')
        at = nul + 21
    return rows


def _git(capture, *, parent=None):
    amendment._keys(capture, {'revision', 'observed_at', 'commit_raw', 'trees', 'ledger_raw'}, 'git_capture_shape')
    _need(type(capture['trees']) is dict and set(capture['trees']) == {'', 'docs', 'docs/v4'}, 'tree_proof_shape')
    observed = amendment._time(capture['observed_at'])
    raw = _raw(capture['ledger_raw'], 1114112, 'ledger_capture_size')
    tree_id = _commit(capture['commit_raw'], capture['revision'], parent)
    for directory, entry in (('', b'docs'), ('docs', b'v4')):
        entries = _tree(capture['trees'][directory], tree_id)
        _need(entry in entries and entries[entry][0] == b'40000', 'tree_path')
        tree_id = entries[entry][1]
    entries = _tree(capture['trees']['docs/v4'], tree_id)
    _need(entries.get(b'V4_WORK_PACKAGES.md') == (b'100644', _oid('blob', raw)), 'ledger_blob_binding')
    return observed


def _plan(ledger):
    try:
        text = ledger.decode('utf-8')
    except UnicodeError:
        raise amendment.AmendmentError('ledger_encoding') from None
    _need(text.count(amendment.BEGIN) == text.count(amendment.END) == 1, 'fragment_count')
    start, end = text.index(amendment.BEGIN) + len(amendment.BEGIN), text.index(amendment.END)
    _need(start < end, 'fragment_order')
    match = re.fullmatch(r'\s*```json\s*([\s\S]*?)\s*```\s*', text[start:end])
    _need(match is not None, 'fragment_fence')
    return amendment._data(_json(match.group(1).encode('utf-8'), 524288), 524288)


def create_current_proposal(base_capture, advice, now):
    """Create a NEW draft from supplied exact Git objects; never rebase a draft."""
    observed = _git(base_capture)
    _raw(base_capture['ledger_raw'], 1048576, 'ledger_capture_size')
    at = amendment._time(now)
    _need(observed <= at and (at - observed).total_seconds() <= 86400, 'source_observation_time')
    advice = amendment._data(advice, 16384)
    amendment._keys(advice, {'goalContribution', 'responsibilitySuggestion', 'acceptanceAdditions'}, 'advice_shape')
    plan = _plan(base_capture['ledger_raw'])
    task = amendment._validate_plan(plan, observed)
    revision = base_capture['revision']
    prefix = 'https://github.com/' + PROJECT + '/blob/' + revision + '/'
    original = {'id': task['id'], 'wpId': task['wp_id'], 'status': task['status'], 'state': task['state'],
                'ownerRole': task['owner_role'], 'authorization': {'reference': task['authorization_ref'], 'expiresAt': task['authorization_expires_at']},
                'dependencies': list(task['depends_on']), 'acceptance': list(task['acceptance']), 'nextAction': task['next_action'],
                'blockedReason': task['blocked_reason'] if task['blocked_reason'].strip() else None, 'updatedAt': task['updated_at'],
                'progress': {'checkpoint': task['progress']['checkpoint'], 'milestone': task['progress']['milestone'], 'evidenceRefs': list(task['progress']['evidence_refs'])}}
    proposal = {'format': 'v4-management-proposal/1', 'status': 'draft', 'submissionStatus': 'not_submitted', 'preparedAt': now,
                'registered': False, 'assigned': False, 'accepted': False, 'executionAuthorized': False, 'authorityWritten': False, 'providerLive': False,
                'subject': {'project': PROJECT, 'taskId': TASK, 'wpId': 'WP-303', 'sourceRevision': revision, 'ledgerSha256': _sha(base_capture['ledger_raw']),
                            'sourceUrl': prefix + LEDGER, 'sourceObservedAt': base_capture['observed_at'],
                            'sourceBinding': 'caller_supplied_frozen_snapshot_not_independently_verified', 'originalTask': original},
                'goalReference': {'kind': 'proposed_document_reference', 'path': amendment.CHARTER, 'revision': revision,
                                  'href': prefix + amendment.CHARTER, 'relationship': 'proposed_not_registered',
                                  'scope': 'V4 engineering resource pool; no cross-project Runtime scope expansion'},
                'proposed': advice,
                'registration': {'status': 'not_submitted', 'mode': 'lead_review_existing_task', 'taskLedger': LEDGER,
                                 'taskLedgerUrl': prefix + LEDGER, 'eventLedger': ISSUE,
                                 'nextAction': 'Project Lead reconciles this exact source revision, original task and existing decisions before an original-ledger amendment; export is not submission.'}}
    proposal = amendment._data(proposal, 65536)
    amendment._proposal(task, revision, _sha(base_capture['ledger_raw']), proposal, at)
    return {'format': 'v4-management-current-proposal/1', 'status': 'draft_from_supplied_git_objects', **FALSE_FLAGS,
            'proposal': proposal, 'source': {'revision': revision, 'ledger_sha256': _sha(base_capture['ledger_raw']),
                                           'observed_at': base_capture['observed_at'], 'git_objects_consistent': True,
                                           'authenticity_verified': False, 'current_branch_observed': False}}


def _binding(packet, identity, review_hash, review_subject_hash):
    return {'format': 'v4-management-registration-binding/1', 'publication_identity': identity,
            'task_id': TASK, 'repository': PROJECT, 'branch': BRANCH,
            'base_revision': packet['before']['revision'], 'before_ledger_sha256': packet['before']['ledger_sha256'],
            'after_ledger_sha256': packet['after']['ledger_sha256'],
            'proposal_sha256': packet['bindings']['proposal_sha256'], 'selection_sha256': packet['bindings']['selection_sha256'],
            'review_ref': packet['bindings']['review_ref'], 'amendment_marker': packet['marker'],
            'hash_scheme': 'canonical-json-sortkeys-utf8-sha256',
            'review_body_sha256': review_hash, 'selection_review_subject_sha256': review_subject_hash}


def _same(left, right, code):
    _need(amendment._canonical(left) == amendment._canonical(right), code)


def verify_registration(base_capture, proposal, reviewed_selection, prepared_at, capture, now, *, expected_publication_identity):
    """Check supplied original observations, NOT their authenticity or permissions.

    readback_pages_raw is the original all-pages Issue #3 JSON response, not the
    extracted body or a single-comment GET. publication_identity pins an existing
    external journal basename; the function never generates/replaces that identity.
    Any unknown/partial observation remains unresolved without suggesting a retry.
    """
    result = {'format': 'v4-management-registration-observation/1', 'status': 'unverifiable_observations', **FALSE_FLAGS,
              'reason_codes': [], 'publication_identity': None, 'source_revision': None, 'observed_commit': None,
              'comment_url': None, 'observation_time': None, 'current_branch_verified': False,
              'retry_permitted': False, 'display': {'status': '登记观察尚未核实', 'next_action': '保留原操作，沿既有 Lead 记录对账；不要重新发布。'}}
    try:
        _need(type(expected_publication_identity) is str and IDENTITY.fullmatch(expected_publication_identity), 'publication_identity')
        result['publication_identity'] = expected_publication_identity
        _git(base_capture)
        at, prepared = amendment._time(now), amendment._time(prepared_at)
        _need(prepared <= at, 'observation_time')
        packet = amendment.prepare_amendment(base_capture['ledger_raw'], base_capture['revision'], proposal, reviewed_selection, prepared_at)
        _need(proposal['subject']['sourceObservedAt'] == base_capture['observed_at'], 'base_observation_binding')
        amendment._keys(capture, {'publication_identity', 'observed_at', 'git', 'remote_ref_raw', 'intent_raw', 'final_raw', 'comment_body_raw', 'review_body_raw', 'readback_pages_raw'}, 'capture_shape')
        _need(capture['publication_identity'] == expected_publication_identity, 'publication_identity')
        observed = amendment._time(capture['observed_at'])
        _need(prepared <= observed <= at, 'observation_time')
        if (at - observed).total_seconds() > 86400:
            result['status'] = 'stale_observation'
            result['reason_codes'] = ['observation_too_old']
            return result
        review_raw = _raw(capture['review_body_raw'], 131072, 'review_size')
        try:
            review_body = review_raw.decode('utf-8')
        except UnicodeError:
            raise amendment.AmendmentError('review_encoding') from None
        review_subject_hash = _sha(amendment._canonical({k: v for k, v in reviewed_selection.items() if k != 'review_ref'}))
        review_marker = '<!-- v4-management-selection-subject:' + review_subject_hash + ' -->'
        transcript_header = '[Project Lead · 意见处理]\n\n独立评审转录：guardian_independent_review（由 Project Lead 代发布）\n\n'
        review_role_matches = review_body.startswith('[Advisor · 评审]\n') or review_body.startswith(transcript_header)
        _need(review_role_matches and review_body.count(review_marker) == 1
              and review_marker in review_body.splitlines(), 'review_subject_binding')
        binding = _binding(packet, expected_publication_identity, _sha(review_raw), review_subject_hash)
        intent, final = _json(capture['intent_raw'], 131072), _json(capture['final_raw'], 131072)
        _need(type(intent) is dict and type(final) is dict, 'journal_shape')
        if intent.get('state') != 'push_intent' or final.get('state') != 'published_verified':
            result['status'] = 'unknown_or_partial'
            result['reason_codes'] = ['original_journal_not_terminal']
            return result
        required = {'state', 'marker', 'expected_remote_parent', 'management_binding', 'created_at', 'subject_sha', 'body_sha256', 'read_count'}
        optional = {'body_path', 'source_sha', 'public_ledger_sha256', 'public_review_sha256'}
        terminal = {'remote_head_verified', 'comment_id', 'url', 'readback_sha256', 'published_at', 'verified_at'}
        _need(required <= set(intent) <= required | optional and required | {'remote_head_verified', 'comment_id', 'url', 'readback_sha256'} <= set(final) <= required | optional | terminal, 'journal_shape')
        _same(intent.get('management_binding'), binding, 'intent_binding')
        _same(final.get('management_binding'), binding, 'final_binding')
        # Preserve all captured original intent fields except the observed terminal phase.
        for key, value in intent.items():
            if key != 'state':
                _same(final.get(key), value, 'journal_identity_or_intent_changed')
        _need(intent.get('marker') == packet['marker'] and intent.get('expected_remote_parent') == base_capture['revision'], 'journal_parent_marker')
        intent_time = amendment._time(intent.get('created_at'))
        _need(prepared <= intent_time <= observed, 'journal_time')
        _need(type(capture['git']) is dict and capture['git'].get('observed_at') == capture['observed_at'], 'git_observation_binding')
        _git(capture['git'], parent=base_capture['revision'])
        # Outside the one fixed ledger path, every captured tree entry must remain unchanged.
        for directory, child in (('', b'docs'), ('docs', b'v4'), ('docs/v4', b'V4_WORK_PACKAGES.md')):
            old_raw, new_raw = base_capture['trees'][directory], capture['git']['trees'][directory]
            old_entries = _tree(old_raw, _oid('tree', old_raw))
            new_entries = _tree(new_raw, _oid('tree', new_raw))
            _need({k: v for k, v in old_entries.items() if k != child} == {k: v for k, v in new_entries.items() if k != child}, 'unrelated_tree_change')
        commit = capture['git']['revision']
        _need(capture['git']['ledger_raw'] == packet['amended_ledger'], 'amended_ledger_mismatch')
        _need(intent.get('subject_sha') == commit and final.get('subject_sha') == commit and final.get('remote_head_verified') == commit, 'journal_commit_binding')
        remote = _json(capture['remote_ref_raw'], 65536)
        _need(type(remote) is dict and remote.get('ref') == 'refs/heads/' + BRANCH and type(remote.get('object')) is dict
              and remote['object'].get('type') == 'commit' and type(remote['object'].get('sha')) is str and amendment.SHA.fullmatch(remote['object']['sha'])
              and remote['object'].get('url') == API + '/git/commits/' + remote['object']['sha'], 'remote_ref_shape')
        if remote['object'].get('sha') != commit:
            result['status'] = 'stale_observation'
            result['reason_codes'] = ['observed_branch_advanced_or_conflicted']
            return result
        raw_body = _raw(capture['comment_body_raw'], 131072, 'comment_size')
        try:
            body = raw_body.decode('utf-8')
        except UnicodeError:
            raise amendment.AmendmentError('comment_encoding') from None
        header = '[Project Lead · 意见处理]\n\n' + packet['marker'] + '\n\n'
        _need(body.startswith(header) and body.splitlines().count(packet['marker']) == 1, 'comment_role_or_marker')
        _need(intent.get('body_sha256') == _sha(raw_body) and final.get('body_sha256') == _sha(raw_body), 'comment_body_hash')
        _need(body.count(BIND_BEGIN) == body.count(BIND_END) == 1, 'comment_binding_count')
        start, end = body.index(BIND_BEGIN) + len(BIND_BEGIN), body.index(BIND_END)
        _need(start < end, 'comment_binding_shape')
        fenced = re.fullmatch(r'\s*```json\s*([\s\S]*?)\s*```\s*', body[start:end])
        _need(fenced is not None, 'comment_binding_shape')
        comment_binding = _json(fenced.group(1).encode('utf-8'), 32768)
        _same(comment_binding, {**binding, 'commit': commit, 'registered': False, 'assigned': False, 'accepted': False}, 'comment_binding')
        pages = _json(capture['readback_pages_raw'], 4194304)
        _need(type(pages) is list and 0 < len(pages) <= 64 and all(type(page) is list and len(page) <= 100 for page in pages), 'readback_pages_shape')
        comments = [comment for page in pages for comment in page]
        _need(len(comments) <= 6400 and all(type(row) is dict and type(row.get('id')) is int and row['id'] > 0 for row in comments), 'readback_comments_shape')
        _need(len({row['id'] for row in comments}) == len(comments), 'duplicate_comment_id')
        comment_id = final.get('comment_id')
        _need(type(comment_id) is int and comment_id > 0, 'comment_id')
        matches = [row for row in comments if row['id'] == comment_id]
        _need(len(matches) == 1, 'comment_missing')
        row = matches[0]
        url = ISSUE + '#issuecomment-' + str(comment_id)
        _need(row.get('body') == body and row.get('issue_url') == API + '/issues/3' and row.get('html_url') == url
              and final.get('url') == url and type(row.get('user')) is dict and row['user'].get('login') == 'oowanghuan', 'comment_readback_binding')
        review_id = int(reviewed_selection['review_ref'].rsplit('-', 1)[1])
        review_rows = [r for r in comments if r['id'] == review_id]
        _need(review_id != comment_id and len(review_rows) == 1, 'review_comment_missing')
        review = review_rows[0]
        _need(review.get('body') == review_body and review.get('issue_url') == API + '/issues/3'
              and review.get('html_url') == reviewed_selection['review_ref'] and type(review.get('user')) is dict
              and review['user'].get('login') == 'oowanghuan', 'review_comment_binding')
        _need(amendment._time(proposal['preparedAt']) <= amendment._time(review.get('created_at')) <= amendment._time(review.get('updated_at')) <= prepared, 'review_comment_time')
        created, updated = amendment._time(row.get('created_at')), amendment._time(row.get('updated_at'))
        _need(intent_time <= created <= updated <= observed, 'comment_time')
        published = amendment._time(final['published_at']) if 'published_at' in final else created
        verified = amendment._time(final['verified_at']) if 'verified_at' in final else observed
        _need(created <= published <= verified <= observed and updated <= verified, 'terminal_journal_time')
        _need(final.get('readback_sha256') == _sha(capture['readback_pages_raw']), 'pages_raw_hash')
        _need(type(final.get('read_count')) is int and 1 <= final['read_count'] < len(comments), 'pages_count')
        result.update(status='internally_consistent_observations', source_revision=base_capture['revision'], observed_commit=commit,
                      comment_url=url, observation_time=capture['observed_at'],
                      original_prepublication_read_count=final['read_count'], observed_readback_count=len(comments),
                      input_hashes={'base_ledger': _sha(base_capture['ledger_raw']), 'amended_ledger': _sha(capture['git']['ledger_raw']),
                                    'intent_raw': _sha(capture['intent_raw']), 'final_raw': _sha(capture['final_raw']),
                                    'comment_body_raw': _sha(raw_body), 'review_body_raw': _sha(review_raw), 'readback_pages_raw': _sha(capture['readback_pages_raw']),
                                    'remote_ref_raw': _sha(capture['remote_ref_raw'])},
                      display={'status': '原登记观察内部一致（来源尚未认证）', 'next_action': '可信 Lead 接入核验原始采集来源和完整记录后，才可报告登记到该历史版本；不代表分派或验收。'})
        return result
    except amendment.AmendmentError as exc:
        result['status'] = 'conflicting_observations'
        result['reason_codes'] = [exc.code]
        return result
    except (KeyError, TypeError, ValueError, IndexError, RecursionError, UnicodeError):
        result['status'] = 'unverifiable_observations'
        result['reason_codes'] = ['malformed_observation']
        return result
