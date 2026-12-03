"""Public/synthetic events only; all transport is fake inside the A01 fixture."""
import contextlib
import copy
import io
import json
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch

import continuation
import poll

SHA = 'a' * 40
OTHER = 'b' * 40


def row(identifier, body, author=None):
    return {'id': identifier, 'body': body, 'user': {'login': author or poll.OWNER}}


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.request = row(100, '[Project Lead · 请复核] 受审 SHA `' + SHA + '`')
        self.advice = row(101, '[Advisor · 评审] 对应100；受审 SHA `' + SHA + '` GO')

    def test_known_leading_marker_and_whitespace_preserve_exact_event(self):
        request = dict(self.request, body=' \n<!-- v4-manual-checkpoint:20261129 -->\n' + self.request['body'])
        self.assertEqual(poll.pending([request, self.advice]), [(self.advice, SHA)])

    def test_marked_reply_closes_same_event_without_replay(self):
        reply = row(102, '\n<!-- v4-pl:101:' + SHA + ' -->\n[Project Lead · 意见处理] 101 ' + SHA)
        self.assertEqual(poll.pending([self.request, self.advice, reply]), [])

    def test_unknown_marker_or_embedded_role_does_not_become_command(self):
        for prefix in ['<!-- arbitrary -->\n', '> ', 'example:\n', '```\n', '<!-- v4-manual-checkpoint:bad -->\n']:
            with self.subTest(prefix=prefix):
                request = dict(self.request, body=prefix + self.request['body'])
                self.assertEqual(poll.pending([request, self.advice]), [])

    def test_foreign_author_marker_cannot_create_request_or_receipt(self):
        forged = dict(self.request, user={'login': 'unrecognized'})
        self.assertEqual(poll.pending([forged, self.advice]), [])
        reply = row(102, '[Project Lead · 意见处理] 101 ' + SHA, author='unrecognized')
        self.assertEqual(poll.pending([self.request, self.advice, reply]), [(self.advice, SHA)])

    def test_review_target_must_match_request_target_not_incidental_hash(self):
        request = dict(self.request, body=self.request['body'] + '; tested implementation ' + OTHER)
        wrong = dict(self.advice, body=self.advice['body'].replace(SHA, OTHER))
        self.assertEqual(poll.pending([request, wrong]), [])

    def test_incidental_citation_and_wrong_id_do_not_match(self):
        wrong = dict(self.advice, body=self.advice['body'].replace('100', '2100'))
        self.assertEqual(poll.pending([self.request, wrong]), [])

    def test_marker_hash_does_not_supply_or_override_review_target(self):
        marked = dict(self.advice, body='<!-- v4-pl:101:' + OTHER + ' -->\n' + self.advice['body'])
        self.assertEqual(poll.pending([self.request, marked]), [(marked, SHA)])
        missing = dict(self.advice, body='<!-- v4-pl:101:' + SHA + ' -->\n[Advisor · 评审] 100; object unknown')
        self.assertEqual(poll.pending([self.request, missing]), [(missing, 'unbound')])

    def test_prior_receipt_cannot_close_a_future_event(self):
        earlier = row(99, '[Project Lead · 意见处理] 101 ' + SHA)
        self.assertEqual(poll.pending([earlier, self.request, self.advice]), [(self.advice, SHA)])

    def test_new_review_request_can_carry_exact_prior_event_receipt(self):
        for role in poll.REQUEST_ROLES:
            with self.subTest(role=role):
                receipt = row(102, role + ' 新受审 SHA `' + OTHER + '`\n'
                              '<!-- v4-pl:101:' + SHA + ' -->')
                self.assertEqual(poll.pending([self.request, self.advice, receipt]), [])

    def test_both_request_roles_keep_plain_prior_review_mentions_pending(self):
        for role in poll.REQUEST_ROLES:
            for target in (SHA, OTHER):
                with self.subTest(role=role, target=target):
                    mention = row(102, role + ' 新受审 SHA `' + target + '`; 旧意见101 ' + SHA + '仍待处理')
                    self.assertEqual(poll.pending([self.request, self.advice, mention]), [(self.advice, SHA)])

    def test_both_request_roles_keep_orphan_mentions_visible(self):
        orphan = row(101, '[Advisor · 评审] 整体进展 ' + SHA)
        for role in poll.REQUEST_ROLES:
            with self.subTest(role=role):
                mention = row(102, role + ' 新受审 SHA `' + OTHER + '`; 旧意见101 ' + SHA + '仍待处理')
                self.assertEqual(poll.pending([orphan, mention]), [])
                self.assertEqual([x['comment_id'] for x in poll.review_audit([orphan, mention])['unhandled']], [101])
                receipt = dict(mention, body=mention['body'] + '\n<!-- v4-pl:101:' + SHA + ' -->')
                self.assertEqual(poll.review_audit([orphan, receipt])['unhandled'], [])

    def test_request_receipts_require_exact_event_and_sha(self):
        for role in poll.REQUEST_ROLES:
            for event in ('v4-pl:1101:' + SHA, 'v4-pl:101:' + OTHER, 'v4-pl:101:unbound'):
                with self.subTest(role=role, event=event):
                    wrong = row(102, role + ' 旧意见101 ' + SHA + '仍待处理\n' + poll.marker(event))
                    self.assertEqual(poll.pending([self.request, self.advice, wrong]), [(self.advice, SHA)])

    def test_dedicated_legacy_receipt_roles_still_close_exact_review(self):
        for role in ('[Project Lead · 意见处理]', '[Project Lead · 裁定已接收]'):
            with self.subTest(role=role):
                reply = row(102, role + ' 已处理101，原受审SHA ' + SHA)
                self.assertEqual(poll.pending([self.request, self.advice, reply]), [])

    def test_orphan_review_is_audited_not_automatically_authorized(self):
        proactive = row(103, '[Advisor · 评审] 整体进展 REVISE，当前HEAD `' + SHA + '`')
        self.assertEqual(poll.pending([proactive]), [])
        audit = poll.review_audit([proactive])
        self.assertEqual(audit['unhandled'], [{'comment_id': 103, 'subject_sha': SHA,
                                             'reason': 'no_matching_review_request'}])

    def test_foreground_receipt_closes_orphan_audit_only_for_exact_object(self):
        proactive = row(103, '[Advisor · 评审] 整体进展 `' + SHA + '`')
        wrong = row(104, '[Project Lead · 意见处理] 103 ' + OTHER)
        self.assertTrue(poll.review_audit([proactive, wrong])['unhandled'])
        reply = row(105, '[Project Lead · 意见处理] 103 ' + SHA)
        self.assertEqual(poll.review_audit([proactive, wrong, reply])['unhandled'], [])

    def test_prose_with_role_is_only_audit_warning_not_a_pending_event(self):
        quoted = row(103, '引用示例\n[Advisor · 评审] 100 ' + SHA)
        self.assertEqual(poll.pending([self.request, quoted]), [])
        self.assertEqual(poll.review_audit([self.request, quoted])['unclassified_role_mentions'], [103])

    def test_unknown_author_not_added_to_operational_audit(self):
        foreign = row(103, '[Advisor · 评审] ' + SHA, author='unrecognized')
        self.assertEqual(poll.review_audit([foreign])['unhandled'], [])

    def test_duplicate_ids_fail_closed_before_selection(self):
        for duplicate in [copy.deepcopy(self.advice), dict(self.advice, body='changed')]:
            with self.subTest(duplicate=duplicate):
                with self.assertRaises(ValueError):
                    poll.pending([self.request, self.advice, duplicate])

    def test_ambiguous_linked_review_remains_one_unbound_investigation(self):
        ambiguous = dict(self.advice, body='[Advisor · 评审] 100 ' + SHA + ' ' + OTHER)
        self.assertEqual(poll.pending([self.request, ambiguous]), [(ambiguous, 'unbound')])


class LegacyReceiptTests(unittest.TestCase):
    def setUp(self):
        self.advice, self.receipt = json.loads(Path(__file__).with_name('legacy-receipt.json').read_text())

    def assert_open(self, advice, receipt):
        jobs, audit = poll.review_selection([advice, receipt])
        self.assertEqual(jobs, [])
        self.assertEqual([x['comment_id'] for x in audit['unhandled']], [advice['id']])

    def test_exact_historical_combined_receipt_preserves_closed_input(self):
        self.assertEqual(poll.review_selection([self.advice, self.receipt]),
                         ([], {'unhandled': [], 'unclassified_role_mentions': []}))
        self.assert_open(self.advice, dict(self.receipt, body='[Project Lead · 请复核]'))

    def test_historical_receipt_body_or_event_body_edits_fail_visible(self):
        for advice, receipt in [(dict(self.advice, body=self.advice['body'] + '\n'), self.receipt),
                                (self.advice, dict(self.receipt, body=self.receipt['body'] + '\n'))]:
            with self.subTest(advice_changed=advice != self.advice):
                self.assert_open(advice, receipt)

    def test_historical_receipt_ids_author_and_target_are_not_transferable(self):
        for change in [dict(id=self.receipt['id'] + 1), dict(user={'login': 'unrecognized'})]:
            with self.subTest(change=change):
                self.assert_open(self.advice, dict(self.receipt, **change))
        self.assert_open(dict(self.advice, id=self.advice['id'] + 1), self.receipt)
        self.assertFalse(poll.legacy_receipt(self.advice, OTHER, [self.receipt]))
        self.assertFalse(poll.legacy_receipt(dict(self.advice, user={'login': 'unrecognized'}),
                                          '17e65ec619b2e729cb81bd80f5d4f437099a27b6', [self.receipt]))


class OperationalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.bind = patch.object(poll, 'BASE', self.base)
        self.bind.start(); self.addCleanup(self.bind.stop)

    def test_paginated_orphan_blocks_continuation_and_is_visible(self):
        advice = row(103, '[Advisor · 评审] proactive ' + SHA)
        def api(path, payload=None, paginate=False):
            self.assertIsNone(payload)
            if path == 'user': return {'login': poll.OWNER}
            if path == poll.ISSUE_PATH: return {'state': 'open'}
            if path == poll.REF_PATH: return {'object': {'sha': SHA}}
            if path == poll.ISSUE_PATH + '/comments?per_page=100':
                self.assertTrue(paginate)
                return [[row(1, 'ordinary note')], [advice]]
            self.fail(path)
        with patch.object(poll, 'api', side_effect=api), patch.object(poll, 'notify', return_value={'state':'awaiting_model_ack'}) as notify, \
                patch.object(poll, 'notify_continuation', return_value={'state': 'deferred'}) as pulse, \
                contextlib.redirect_stdout(io.StringIO()):
            poll.main()
        result = json.loads((self.base / 'last-run.json').read_text())
        self.assertEqual(result['pending'], 0)
        self.assertEqual(result['comments_read'], 2)
        self.assertEqual(result['review_audit']['unhandled'][0]['comment_id'], 103)
        self.assertTrue(pulse.call_args.kwargs['pending_advisor'])
        notify.assert_called_once_with(self.base, advice, SHA)
        self.assertEqual(result['waiting'][1]['notification']['state'],'awaiting_model_ack')

    def test_expired_budget_is_reported_before_missing_socket(self):
        continuation.atomic(self.base / 'continuation-config.json', dict(
            enabled=True, owner_paused=False, blocked_reason=None, expires_at='2000-01-01T00:00:00Z'))
        continuation.atomic(self.base / 'session-binding.json', dict(
            enabled=True, thread_id='11111111-1111-1111-1111-111111111111', cwd='/synthetic', socket_path='/missing'))
        with patch.object(continuation, 'NativeClient', side_effect=AssertionError('must not connect')) as native:
            result = continuation.notify_continuation(self.base, lambda *a, **k: self.fail('remote read'))
        self.assertEqual(result, {'state': 'blocked', 'reason': 'local continuation registration expired'})
        native.assert_not_called()

    def test_paused_budget_does_not_connect(self):
        continuation.atomic(self.base / 'continuation-config.json', dict(enabled=True, owner_paused=True))
        with patch.object(continuation, 'NativeClient') as native:
            result = continuation.notify_continuation(self.base, lambda *a, **k: self.fail('remote read'))
        self.assertIn('pause', result['reason'])
        native.assert_not_called()

    def test_transient_get_retries_are_bounded(self):
        failed = types.SimpleNamespace(returncode=1, stdout='', stderr='TLS handshake timeout')
        success = types.SimpleNamespace(returncode=0, stdout='{}', stderr='')
        with patch.object(poll.subprocess, 'run', side_effect=[failed, failed, success]) as run, \
                patch.object(poll.time, 'sleep') as sleep:
            self.assertEqual(poll.api('user'), {})
        self.assertEqual(run.call_count, 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2])

    def test_failed_get_exhausts_three_attempts(self):
        failed = types.SimpleNamespace(returncode=1, stdout='', stderr='connection reset by peer')
        with patch.object(poll.subprocess, 'run', return_value=failed) as run, patch.object(poll.time, 'sleep'):
            with self.assertRaises(RuntimeError): poll.api('user')
        self.assertEqual(run.call_count, 3)

    def test_post_timeout_is_never_retried(self):
        with patch.object(poll.subprocess, 'run', side_effect=subprocess.TimeoutExpired(['gh'], 90)) as run:
            with self.assertRaises(subprocess.TimeoutExpired):
                poll.api(poll.ISSUE_PATH + '/comments', payload={'body': 'reviewed fixture'})
        self.assertEqual(run.call_count, 1)

    def test_nontransient_read_and_failed_post_are_not_retried(self):
        for path, payload, error in [('user', None, 'HTTP 401 unauthorized'),
                                      (poll.ISSUE_PATH + '/comments', {'body': 'fixture'}, 'TLS handshake timeout')]:
            with self.subTest(payload=payload):
                failed = types.SimpleNamespace(returncode=1, stdout='', stderr=error)
                with patch.object(poll.subprocess, 'run', return_value=failed) as run:
                    with self.assertRaises(RuntimeError): poll.api(path, payload=payload)
                self.assertEqual(run.call_count, 1)

    def test_timeout_get_retries_but_malformed_json_does_not(self):
        success = types.SimpleNamespace(returncode=0, stdout='{}', stderr='')
        with patch.object(poll.subprocess, 'run', side_effect=[subprocess.TimeoutExpired(['gh'], 90), success]) as run, \
                patch.object(poll.time, 'sleep'):
            self.assertEqual(poll.api('user'), {})
        self.assertEqual(run.call_count, 2)
        with patch.object(poll.subprocess, 'run', return_value=types.SimpleNamespace(
                returncode=0, stdout='incomplete JSON', stderr='')) as run:
            with self.assertRaises(ValueError): poll.api('user')
        self.assertEqual(run.call_count, 1)

    def test_read_failure_is_not_reported_as_zero_pending_or_completion(self):
        def api(path, **kwargs):
            if path == 'user': return {'login': poll.OWNER}
            if path == poll.ISSUE_PATH: return {'state': 'open'}
            raise RuntimeError('fixture network read failed')
        with patch.object(poll, 'api', side_effect=api), patch.object(poll, 'notify') as notify, \
                patch.object(poll, 'notify_continuation') as pulse, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit): poll.main()
        result = json.loads((self.base / 'last-run.json').read_text())
        self.assertEqual(result['status'], 'failed')
        self.assertNotIn('pending', result)
        notify.assert_not_called(); pulse.assert_not_called()


if __name__ == '__main__':
    unittest.main()
