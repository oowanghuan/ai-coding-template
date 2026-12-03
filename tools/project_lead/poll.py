#!/usr/bin/env python3
"""Restricted V4 #3 broker: reads, existing-session notifications, reviewed replies.

No candidate execution, new/resumed session, local repository access, Git write or push.
Notifications target one pre-bound loaded session without changing its permissions.
Outbox entries are prepared by the foreground Project Lead, outside candidate trees.
Unprepared requests remain pending for Project Lead, without a new Owner approval gate.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from session_delivery import notify
from continuation import notify_continuation, inspect_work

BASE = Path(__file__).resolve().parent
GH = '/opt/homebrew/bin/gh'
REPO = 'oowanghuan/ai-coding-template'
OWNER = 'oowanghuan'
ISSUE_PATH = 'repos/' + REPO + '/issues/3'
REVIEW_REFS = {name: 'repos/' + REPO + '/git/ref/heads/' + name
               for name in ('v4/design', 'v4/first-batch', 'v4/next-batch-plan', 'v4/local-execution')}
REF_PATH = REVIEW_REFS['v4/design']
SHA = re.compile(r'(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])')
PREFIXES = {'needs_review': '[Project Lead · 请复核]', 'closed': '[Project Lead · 意见处理]',
            'needs_owner': '[Project Lead · 意见处理]', 'result': '[Project Lead · 意见处理]'}
REQUEST_ROLES = ('[Project Lead · 请评审]', '[Project Lead · 请复核]')
RECEIPT_ROLES = ('[Project Lead · 意见处理]', '[Project Lead · 请复核]', '[Project Lead · 裁定已接收]')
MARKER_RECEIPT_ROLES = RECEIPT_ROLES + ('[Project Lead · 换机接管回执]',)
DECISION_ROLES = ('[Advisor · Owner 裁定转记]', '[Owner · 裁定]')
ADVICE_ROLES = ('[Advisor · 协作建议]', '[Advisor · 交付推进建议]', '[Advisor · 交接协调]',
                '[Advisor · 运维协调]', '[Advisor · 主动巡检]', '[Advisor · 整改]')
# One frozen pre-marker product-input receipt, reconciled from the full #3
# history. This is compatibility data, not a rule for interpreting new prose.
# Both raw bodies, IDs, author and object must still match; edits fail visible.
LEGACY_RECEIPTS = {
    7210691008: (
        '17e65ec619b2e729cb81bd80f5d4f437099a27b6',
        '468b0dbb1fc86924413f9d5e1913e6db4722879657cebc0ea4c79a5c7ce8ea9b',
        7211097725,
        '82d7f647728094965f01aafffab317dc047a3c6e15dcfd8efd3866e99ab0a529'),
}
# Only deployed historical marker grammars are accepted, never arbitrary HTML.
LEADING_MARKER = re.compile(
    r'<!-- (?:v4-pl:[0-9]+:(?:[0-9a-f]{40}|unbound)|'
    r'v4-(?:manual-checkpoint|reboot-recovery):[0-9]{8}) -->[ \t]*(?:\r?\n|$)')
TRANSIENT_GET = re.compile(
    r'TLS handshake timeout|i/o timeout|connection (?:reset|refused)|'
    r'temporary failure in name resolution|HTTP 50[234]\b', re.I)
os.umask(0o077)

def now():
    return datetime.now(timezone.utc).isoformat()

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def atomic(path, value):
    tmp = path.with_suffix('.tmp')
    with tmp.open('w') as f:
        f.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def safe_environment():
    env = {k: os.environ[k] for k in ('HOME', 'USER', 'LOGNAME', 'TMPDIR', 'LANG', 'LC_ALL') if k in os.environ}
    env.update(PATH='/opt/homebrew/bin:/usr/bin:/bin', GH_PROMPT_DISABLED='1', GH_HOST='github.com')
    return env  # Only the fixed GH broker receives Owner authentication, never candidate code.

def api(path, payload=None, paginate=False):
    allowed_get = path in ('user', ISSUE_PATH, ISSUE_PATH + '/comments?per_page=100') or path in REVIEW_REFS.values()
    allowed_get |= re.fullmatch(r'repos/' + REPO + r'/git/ref/heads/v4/[A-Za-z0-9._/-]+', path) is not None and '..' not in path
    allowed_get |= re.fullmatch(r'repos/' + REPO + r'/contents/docs/v4/V4_WORK_PACKAGES\.md\?ref=[0-9a-f]{40}', path) is not None
    allowed_get |= re.fullmatch(r'repos/' + REPO + r'/compare/[0-9a-f]{40}\.\.\.[0-9a-f]{40}', path) is not None
    if (payload is None and not allowed_get) or (payload is not None and path != ISSUE_PATH + '/comments'):
        raise RuntimeError('Endpoint outside the fixed read/Issue-comment boundary')
    argv = [GH, 'api', path]
    if paginate:
        argv += ['--paginate', '--slurp']
    if payload is not None:
        if set(payload) != {'body'}:
            raise RuntimeError('Only a comment body may be published')
        argv += ['--method', 'POST', '--input', '-']
    # Only reads may be retried. A failed/timed-out POST has an unknown outcome;
    # the original journal remains the recovery key and must never be resent here.
    attempts = 3 if payload is None else 1
    for attempt in range(attempts):
        try:
            p = subprocess.run(argv, cwd=BASE, env=safe_environment(), capture_output=True, text=True,
                               input=json.dumps(payload) if payload is not None else None, timeout=90)
        except subprocess.TimeoutExpired:
            if attempt + 1 == attempts: raise
        else:
            if p.returncode == 0: return json.loads(p.stdout)
            if attempt + 1 == attempts or not TRANSIENT_GET.search(p.stderr):
                raise RuntimeError('GitHub API failed (%s): %s' % (p.returncode, p.stderr[-1000:]))
        time.sleep(2 ** attempt)

def comments():
    return [c for page in api(ISSUE_PATH + '/comments?per_page=100', paginate=True) for c in page]

def key(c, sha):
    return 'v4-pl:%s:%s' % (c['id'], sha)

def marker(operation):
    return '<!-- ' + operation + ' -->'

def cites(body, comment_id):
    return re.search(r'(?<!\d)' + str(comment_id) + r'(?!\d)', body) is not None

def control_prefix(body):
    """Skip complete blank lines, never indentation on a control/content line.

    Role and receipt parsing share this boundary so neither can promote an
    indented example into a command. Original bytes remain the hash input.
    """
    blank_lines = r'\A(?:[ \t]*(?:\r\n|\n|\r))*'
    value = re.sub(blank_lines, '', body)
    leading = []
    for _ in range(4):
        match = LEADING_MARKER.match(value)
        if match is None: break
        leading.append(match.group().rstrip('\r\n'))
        value = re.sub(blank_lines, '', value[match.end():])
    return value, leading

def role_body(body):
    """Initial zero-column role after blank lines and bounded known markers."""
    return control_prefix(body)[0]

def validate_rows(rows):
    seen = set()
    for row in rows:
        if (type(row.get('id')) is not int or row['id'] <= 0 or row['id'] in seen or
                not isinstance(row.get('body'), str) or not isinstance(row.get('user'), dict) or
                not isinstance(row['user'].get('login'), str)):
            raise ValueError('invalid or duplicate comment; full-read reconciliation required')
        seen.add(row['id'])

RECEIPT_LINE = re.compile(r'<!-- (v4-pl:[0-9]+:(?:[0-9a-f]{40}|unbound)) -->[ \t]*\Z')
REVIEW_LINE = re.compile(
    r'<!-- v4-(?:review|control-entry-review|preservation-lock-review|'
    r'resource-console-fixes):[0-9a-f]{40} -->[ \t]*\Z')

def receipt_parts(body):
    """Read control markers only from reserved header/legacy footer positions.

    This is a bounded control format, not a general Markdown interpreter. Raw
    HTML blocks and unfinished inline code conservatively disable later footer
    recognition. Ambiguous input stays visible for foreground reconciliation.
    """
    value, leading = control_prefix(body)
    markers = set()
    for line in leading:
        event = RECEIPT_LINE.fullmatch(line)
        if event: markers.add(event[1])
    if not value.startswith(MARKER_RECEIPT_ROLES + REQUEST_ROLES): return set(), ''
    lines = value.splitlines()
    top, fence, span, opaque = [], None, None, False
    for line in lines:
        if fence:
            top.append(False)
            if re.fullmatch(r' {0,3}' + re.escape(fence[0]) + '{' + str(fence[1]) + r',}[ \t]*', line):
                fence = None
            continue
        opening = re.match(r' {0,3}(`{3,}|~{3,})(.*)\Z', line)
        if opening:
            fence = (opening[1][0], len(opening[1])); top.append(False); continue
        if line.startswith(('    ', '\t')) or re.match(r' {0,3}>', line):
            top.append(False); continue
        if re.match(r' {0,3}<[/!A-Za-z?]', line) and not (
                RECEIPT_LINE.fullmatch(line) or REVIEW_LINE.fullmatch(line)):
            opaque = True
        top.append(not opaque and span is None)
        for ticks in re.findall(r'`+', line):
            if span is None: span = ticks
            elif ticks == span: span = None
    # Canonical header: independent marker lines immediately after the role.
    # Historic footer: terminal marker-only block, including v4-review metadata.
    for positions in (range(1, len(lines)), range(len(lines) - 1, 0, -1)):
        for i in positions:
            if not top[i]: break
            if not lines[i].strip(): continue
            event = RECEIPT_LINE.fullmatch(lines[i])
            if event: markers.add(event[1])
            elif not REVIEW_LINE.fullmatch(lines[i]): break
    return markers, '\n'.join(line for line, visible in zip(lines, top) if visible)

def replies(rows, operation):
    return [c for c in rows if c['user']['login'] == OWNER and
            operation in receipt_parts(c['body'])[0]]

def review_subjects(body):
    # Comparison/source URLs are evidence, not additional review targets.
    plain = re.sub(r'https?://[^\s)<>]+', '', role_body(body)).replace('**', '')
    labeled = set(re.findall(
        r'(?<![原旧整])(?:新完整受审|完整受审|受审)\s*SHA\s*[:：]?\s*[`*]*([0-9a-f]{40})(?![0-9a-f])', plain))
    candidates = labeled or set(SHA.findall(plain))
    # Ambiguous/missing targets remain one visible investigation item, never guessed.
    return sorted(candidates) if len(candidates) == 1 else ['unbound']

def legacy_receipt(comment, sha, later):
    entry = LEGACY_RECEIPTS.get(comment['id'])
    if entry is None: return False
    target, input_hash, receipt_id, receipt_hash = entry
    if (sha != target or comment['user']['login'] != OWNER or
            hashlib.sha256(comment['body'].encode()).hexdigest() != input_hash):
        return False
    return any(r['id'] == receipt_id and r['user']['login'] == OWNER and
               hashlib.sha256(r['body'].encode()).hexdigest() == receipt_hash for r in later)

def review_selection(rows):
    """Select linked reviews and advice notifications; neither grants execution."""
    validate_rows(rows)
    requests = [c for c in rows if c['user']['login'] == OWNER and
                role_body(c['body']).startswith(REQUEST_ROLES)]
    result, unhandled, unclassified = [], [], []
    for c in rows:
        if c['user']['login'] != OWNER: continue
        body = role_body(c['body'])
        decision = body.startswith(DECISION_ROLES)
        advice = body.startswith(ADVICE_ROLES)
        if not (decision or advice or body.startswith('[Advisor · 评审]')):
            if (not body.startswith(RECEIPT_ROLES + REQUEST_ROLES) and
                    (re.match(r'^\[(?:Advisor|Owner) · [^\]\r\n]+\]',body) or
                     any(role in c['body'] for role in ('[Advisor · 评审]',) + DECISION_ROLES + ADVICE_ROLES))):
                if not replies([r for r in rows if r['id']>c['id']],key(c,'unbound')):
                    unclassified.append(c['id'])
            continue
        # Advice has a comment identity, not an inferred code-review target.
        # Native delivery still binds the entire raw body hash and requires a
        # real model ACK. This does not prepare an outbox or grant a budget.
        subjects = ['unbound'] if advice else review_subjects(c['body'])
        for sha in subjects:
            later = [r for r in rows if r['id'] > c['id']]
            # A request can cite an unresolved older review. Both request roles
            # need the exact event marker handled by replies(), even when the
            # request role also appears in RECEIPT_ROLES. Preserve the legacy
            # ID/SHA fallback only for dedicated handling/decision receipts.
            answered = replies(later, key(c, sha)) or legacy_receipt(c, sha, later) or any(
                r['user']['login'] == OWNER and
                role_body(r['body']).startswith(RECEIPT_ROLES) and
                not role_body(r['body']).startswith(REQUEST_ROLES) and
                cites(receipt_parts(r['body'])[1], c['id']) and
                (sha == 'unbound' or sha in receipt_parts(r['body'])[1]) for r in later)
            if answered: continue
            linked = any(r['id'] < c['id'] and cites(c['body'], r['id']) and
                         (sha == 'unbound' or review_subjects(r['body']) == [sha]) for r in requests)
            if decision or advice or linked:
                result.append((c, sha))
            else:
                unhandled.append(dict(comment_id=c['id'], subject_sha=sha, reason='no_matching_review_request'))
    return result, dict(unhandled=unhandled, unclassified_role_mentions=unclassified)

def pending(rows):
    return review_selection(rows)[0]

def review_audit(rows):
    return review_selection(rows)[1]

def public_check(body):
    patterns = [r'/Users/', r'private-research', r'gh[pousr]_[A-Za-z0-9]{20,}',
                r'github_pat_[A-Za-z0-9]{20,}', r'sk-[A-Za-z0-9]{20,}', r'BEGIN .*PRIVATE KEY']
    patterns += json.loads((BASE / 'private-denylist.json').read_text())
    if any(re.search(p, body, re.I) for p in patterns):
        raise RuntimeError('Public content requires Project Lead inspection')

def reconcile(previous, rows, head, compare):
    """Read-only recovery. Never repeat an unknown POST or an old push."""
    found = replies(rows, previous['key'])
    if found:
        if previous['state'] == 'published' and previous.get('comment_id') == found[0]['id']:
            return previous
        return dict(previous, state='published', comment_id=found[0]['id'], reconciled_at=now())
    if previous['state'] in ('posting', 'published'):
        return dict(previous, blocked_reason='Comment outcome unresolved; no automatic resend')
    if previous['state'] == 'push_unknown':
        commit = previous['commit']
        if commit != head and compare(commit, head) not in ('ahead', 'identical'):
            return dict(previous, blocked_reason='Legacy push not confirmed; no automatic push')
        return dict(previous, state='push_confirmed', remote_head=head, reconciled_at=now())
    return previous

def outbox_ref(entry):
    branch = entry.get('expected_branch', 'v4/design')
    if branch not in REVIEW_REFS:
        raise RuntimeError('Review branch outside the fixed allowlist')
    return REVIEW_REFS[branch]

def checked_body(entry, comment, sha, head):
    if entry['comment_id'] != comment['id'] or entry['subject_sha'] != sha:
        raise RuntimeError('Outbox request identity mismatch')
    if entry['advisor_body_sha256'] != digest(comment['body']):
        raise RuntimeError('Advisor text changed since foreground inspection')
    if entry['expected_head'] != head:
        raise RuntimeError('Remote advanced; preserve prepared reply for reconciliation')
    body = entry['body']
    if entry['body_sha256'] != digest(body) or entry['prepared_by'] != 'Project Lead':
        raise RuntimeError('Outbox integrity mismatch')
    if not body.startswith(PREFIXES[entry['disposition']]) or key(comment, sha) not in receipt_parts(body)[0]:
        raise RuntimeError('Incorrect outcome prefix or idempotency marker')
    if not cites(body, comment['id']) or (sha != 'unbound' and sha not in body):
        raise RuntimeError('Missing reviewed comment ID/SHA')
    public_check(body)
    return body

def main():
    lock = (BASE / 'poll.lock').open('a+')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('single_instance_busy')
        return
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    directory = BASE / 'runs' / stamp
    directory.mkdir(parents=True)
    status = {'run_id': stamp, 'started_at': now(), 'trigger': os.environ.get('XPC_SERVICE_NAME', 'manual'),
              'status': 'running', 'mode': 'read_notify_and_reviewed_reply',
              'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'notification_bridge_sha256': hashlib.sha256((Path(__file__).resolve().parent / 'session_delivery.py').read_bytes()).hexdigest(),
              'processed': 0, 'waiting': [], 'steps': []}

    def save():
        atomic(directory / 'result.json', status)
        atomic(BASE / 'last-run.json', status)

    def step(name):
        status['last_successful_step'] = name
        status['steps'].append({'step': name, 'at': now()})
        save()

    try:
        if api('user')['login'] != OWNER:
            raise RuntimeError('Unexpected account; Owner recognition required')
        step('identity_verified')
        issue = api(ISSUE_PATH)
        if issue['state'] != 'open':
            raise RuntimeError('Ledger is closed')
        step('issue_read')
        rows = comments()
        atomic(directory / 'input.json', {'issue': issue, 'comments': rows})
        jobs, audit = review_selection(rows)
        status.update(comments_read=len(rows), pending=len(jobs),
                      review_audit=audit,
                      owner_decisions_seen=sum(c['user']['login'] == OWNER and
                                              role_body(c['body']).startswith(DECISION_ROLES) for c in rows))
        if audit['unhandled']:
            status['waiting'].append({'reason': 'Foreground review reconciliation required',
                                      'unhandled_reviews': audit['unhandled']})
            for event in audit['unhandled']:
                comment=next(c for c in rows if c['id']==event['comment_id'])
                notification=notify(BASE,comment,event['subject_sha'])
                status['waiting'].append({'audit_event':event,'notification':notification,
                                          'reason':'Unlinked review is a reconciliation notification, never execution authority'})
        if audit['unclassified_role_mentions']:
            status['waiting'].append({'reason':'Unknown or noncanonical event requires foreground reconciliation',
                                      'unclassified_events':audit['unclassified_role_mentions']})
        step('pending_selected')
        head = api(REF_PATH)['object']['sha']
        status['remote_head'] = head
        step('remote_head_verified')
        for journal in BASE.glob('operation-*.json'):
            previous = json.loads(journal.read_text())
            updated = reconcile(previous, rows, head, lambda a, b: api('repos/' + REPO + '/compare/' + a + '...' + b)['status'])
            if updated != previous:
                atomic(journal, updated)
        step('journals_reconciled')
        for c, sha in jobs:
            operation = key(c, sha)
            journal = BASE / ('operation-' + digest(operation) + '.json')
            previous = json.loads(journal.read_text()) if journal.exists() else None
            if previous and previous['state'] in ('posting', 'published', 'push_unknown'):
                status['waiting'].append({'key': operation, 'reason': previous.get('blocked_reason', 'Inspect existing receipt')})
                continue
            outbox = BASE / 'outbox' / (str(c['id']) + '-' + sha + '.json')
            if not outbox.exists():
                notification = notify(BASE, c, sha)
                status['waiting'].append({'key': operation, 'reason': 'Await Project Lead handling; candidate execution remains isolated',
                                          'notification': notification})
                step('session_notification_checked')
                continue
            entry = json.loads(outbox.read_text())
            review_ref = outbox_ref(entry)
            reply_head = head if review_ref == REF_PATH else api(review_ref)['object']['sha']
            body = checked_body(entry, c, sha, reply_head)
            step('outbox_verified')
            fresh = comments()
            if not any(key(x, s) == operation for x, s in pending(fresh)):
                step('reply_already_present')
                continue
            live = next(x for x in fresh if x['id'] == c['id'])
            checked_body(entry, live, sha, api(review_ref)['object']['sha'])
            receipt = {'state': 'posting', 'key': operation, 'subject_sha': sha, 'remote_head': reply_head,
                       'review_branch': entry.get('expected_branch', 'v4/design'),
                       'body_sha256': digest(body), 'disposition': entry['disposition'], 'run_id': stamp,
                       'prepared_body': body, 'created_at': now()}
            atomic(journal, receipt)
            step('post_intent_saved')
            posted = api(ISSUE_PATH + '/comments', payload={'body': body})
            receipt.update(state='published', comment_id=posted['id'], published_at=now())
            atomic(journal, receipt)
            status['processed'] += 1
            status.setdefault('published_comment_ids', []).append(posted['id'])
            step('comment_posted')
            if not replies(comments(), operation):
                raise RuntimeError('Comment not yet visible; preserve receipt and reconcile next run')
            step('comment_readback_verified')
        unresolved = any(json.loads(p.read_text()).get('state') in ('posting', 'push_unknown')
                         for p in BASE.glob('operation-*.json'))
        status['work_state'] = inspect_work(BASE,api)
        step('task_state_checked')
        status['continuation'] = notify_continuation(BASE, api, pending_advisor=bool(jobs or audit['unhandled'] or audit['unclassified_role_mentions']),
                                                      unresolved_operations=unresolved)
        step('continuation_checked')
        if status['continuation']['state'] not in ('disabled', 'no_ready_work','completed'):
            status['waiting'].append({'continuation': status['continuation']})
        status['status'] = 'waiting' if status['waiting'] else 'success'
        step('complete')
    except Exception as e:
        status.update(status='failed', error=str(e))
    status['finished_at'] = now()
    save()
    print(json.dumps(status, ensure_ascii=False))
    if status['status'] == 'failed':
        sys.exit(1)

if __name__ == '__main__':
    main()
