"""Quoted examples never acknowledge an event or settle an unknown POST."""
import unittest
from unittest.mock import patch

import poll
from test_recovery import SHA, OTHER, row


class ReceiptPositionTests(unittest.TestCase):
    def setUp(self):
        self.request = row(100, '[Project Lead · 请评审] 受审 SHA `' + SHA + '`')
        self.advice = row(101, '[Advisor · 评审] 对应100；受审 SHA `' + SHA + '`')
        self.event = poll.key(self.advice, SHA)
        self.mark = poll.marker(self.event)

    def bodies(self):
        m = self.mark
        return ['> ' + m, '> 旧回执\n> ' + m,
                '```markdown\n' + m + '\n```', '~~~\n' + m + '\n~~~',
                '````\n```\n' + m + '\n```\n````',
                '```\n' + m, '~~~\n' + m,
                '    ' + m, '\t' + m, '`' + m + '`',
                '例如 ' + m, m + ' 仅为样例',
                '说明\n' + m + '\n旧意见仍待处理']

    def test_both_requests_keep_quoted_fenced_inline_and_body_examples_pending(self):
        for role in poll.REQUEST_ROLES:
            for example in self.bodies():
                with self.subTest(role=role, example=example):
                    reply = row(102, role + '\n\n旧意见仍待处理；以下为引用样例。\n' + example)
                    self.assertEqual(poll.pending([self.request, self.advice, reply]), [(self.advice, SHA)])

    def test_orphan_examples_remain_visible(self):
        orphan = row(101, '[Advisor · 评审] 整体进展 ' + SHA)
        for role in poll.REQUEST_ROLES:
            for example in self.bodies():
                with self.subTest(role=role, example=example):
                    reply = row(102, role + '\n\n仍待处理，样例：\n' + example)
                    self.assertEqual([x['comment_id'] for x in poll.review_audit([orphan, reply])['unhandled']], [101])

    def test_real_header_footer_and_leading_legacy_receipts_close(self):
        for role in poll.REQUEST_ROLES:
            for body in [role + '\n' + self.mark + '\n\n已处理',
                         role + '\n\n已处理\n\n' + self.mark,
                         self.mark + '\n' + role + '\n已处理',
                         role + '\n\n```\n' + self.mark + '\n```\n\n已处理\n' + self.mark,
                         role + '\n已处理\n' + self.mark + '\n<!-- v4-review:' + OTHER + ' -->\n',
                         role + '\n已处理\n' + poll.marker('v4-pl:99:' + OTHER) + '\n' + self.mark]:
                with self.subTest(body=body):
                    self.assertEqual(poll.pending([self.request, self.advice, row(102, body)]), [])

    def test_wrong_header_does_not_promote_correct_marker_in_quote(self):
        for role in poll.REQUEST_ROLES:
            body = role + '\n' + poll.marker('v4-pl:101:' + OTHER) + '\n\n```\n' + self.mark + '\n```'
            self.assertEqual(poll.pending([self.request, self.advice, row(102, body)]), [(self.advice, SHA)])

    def test_reconcile_unknown_post_does_not_accept_quoted_receipt(self):
        previous = {'key': self.event, 'state': 'posting'}
        for role in poll.RECEIPT_ROLES + poll.REQUEST_ROLES:
            reply = row(102, role + '\n\n旧回执样例\n```\n' + self.mark + '\n```')
            result = poll.reconcile(previous, [reply], SHA, lambda *args: self.fail('unexpected compare'))
            self.assertEqual(result['state'], 'posting')
            self.assertNotIn('comment_id', result)
            self.assertIn('blocked_reason', result)

    def test_dedicated_legacy_fallback_ignores_quoted_id_and_sha(self):
        for role in ('[Project Lead · 意见处理]', '[Project Lead · 裁定已接收]'):
            for example in ('> 101 ' + SHA, '```\n101 ' + SHA + '\n```'):
                reply = row(102, role + '\n\n以下为旧样例，仍待处理\n' + example)
                self.assertEqual(poll.pending([self.request, self.advice, reply]), [(self.advice, SHA)])

    def test_unfinished_inline_code_and_html_are_not_footer_receipts(self):
        for prefix in ('未结束的 `代码\n', '<pre>\n', '<!-- example\n'):
            reply = row(102, '[Project Lead · 请复核]\n\n' + prefix + self.mark)
            self.assertEqual(poll.pending([self.request, self.advice, reply]), [(self.advice, SHA)])

    def test_known_footer_metadata_is_not_a_receipt_or_a_quote_container(self):
        for name in ('review', 'control-entry-review', 'preservation-lock-review', 'resource-console-fixes'):
            metadata = '<!-- v4-' + name + ':' + OTHER + ' -->'
            body = '[Project Lead · 请复核]\n\n已处理\n\n' + metadata + '\n' + self.mark
            self.assertEqual(poll.pending([self.request, self.advice, row(102, body)]), [])
            body = '[Project Lead · 请复核]\n\n仍待处理\n\n' + metadata
            self.assertEqual(poll.pending([self.request, self.advice, row(102, body)]), [(self.advice, SHA)])

    def test_leading_marker_indentation_is_preserved_at_every_prefix_boundary(self):
        auxiliary = '<!-- v4-manual-checkpoint:20261129 -->\n'
        for role in poll.REQUEST_ROLES:
            for before in ('', '\n \t\n', auxiliary, auxiliary + ' \t\n'):
                for indent in ('    ', '\t', ' \t'):
                    with self.subTest(role=role, before=before, indent=indent):
                        body = before + indent + self.mark + '\n' + role + '\n旧意见仍待处理'
                        reply = row(102, body)
                        self.assertEqual(poll.pending([self.request, self.advice, reply]), [(self.advice, SHA)])
                        self.assertEqual(poll.replies([reply], self.event), [])
                        # The role behind a code example must not become a request.
                        fake_request = row(100, before + indent + self.mark + '\n' + self.request['body'])
                        self.assertEqual(poll.pending([fake_request, self.advice]), [])

    def test_zero_column_legacy_markers_allow_blank_lines_and_crlf(self):
        auxiliary = '<!-- v4-manual-checkpoint:20261129 -->'
        for role in poll.REQUEST_ROLES:
            for newline in ('\n', '\r\n'):
                for prefix in ('', ' \t' + newline, auxiliary + newline + ' \t' + newline):
                    body = prefix + self.mark + newline + ' \t' + newline + role + newline + '已处理'
                    self.assertEqual(poll.pending([self.request, self.advice, row(102, body)]), [])

    def test_indented_role_after_valid_marker_does_not_become_receipt(self):
        for role in poll.REQUEST_ROLES:
            for indent in ('    ', '\t'):
                body = self.mark + '\n \t\n' + indent + role + '\n旧意见仍待处理'
                self.assertEqual(poll.pending([self.request, self.advice, row(102, body)]), [(self.advice, SHA)])

    def test_legacy_prefix_limit_remains_four_markers(self):
        for count in (4, 5):
            body = (self.mark + '\n') * count + '[Project Lead · 请复核]\n已处理'
            expected = [] if count == 4 else [(self.advice, SHA)]
            self.assertEqual(poll.pending([self.request, self.advice, row(102, body)]), expected)

    def test_outbox_requires_protocol_position_not_quoted_marker(self):
        body = '[Project Lead · 请复核]\n\n引用101 ' + SHA + '\n```\n' + self.mark + '\n```'
        entry = dict(comment_id=101, subject_sha=SHA, advisor_body_sha256=poll.digest(self.advice['body']),
                     expected_head=SHA, body=body, body_sha256=poll.digest(body), prepared_by='Project Lead',
                     disposition='needs_review')
        with patch.object(poll, 'public_check') as public_check:
            with self.assertRaisesRegex(RuntimeError, 'idempotency marker'):
                poll.checked_body(entry, self.advice, SHA, SHA)
            public_check.assert_not_called()
