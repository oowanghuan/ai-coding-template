"""Notification selection only; transport and publication stay fake under A01."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

import poll
import test_poll_continuation as integration


def row(identifier, body, author=None):
    return {'id': identifier, 'body': body, 'user': {'login': author or poll.OWNER}}


class AdviceSelectionTests(unittest.TestCase):
    roles = ('[Advisor · 协作建议]', '[Advisor · 交付推进建议]')

    def test_unsolicited_advice_is_notification_not_code_review(self):
        for role in self.roles:
            advice = row(101, role + ' 多个历史对象 ' + 'a' * 40 + ' ' + 'b' * 40)
            self.assertEqual(poll.pending([advice]), [(advice, 'unbound')])
            self.assertEqual(poll.review_audit([advice])['unhandled'], [])

    def test_advice_never_infers_subject_from_incidental_hash(self):
        advice = row(101, self.roles[0] + ' 旧实现 ' + 'a' * 40)
        self.assertEqual(poll.pending([advice]), [(advice, 'unbound')])

    def test_foreign_quoted_indented_and_embedded_advice_not_delivered(self):
        for role in self.roles:
            for prefix in ('> ', '    ', '\t', '说明\n', '```\n', '<!-- unknown -->\n'):
                self.assertEqual(poll.pending([row(101, prefix + role)]), [])
            self.assertEqual(poll.pending([row(101, role, 'other-account')]), [])

    def test_exact_later_receipt_closes_only_its_event(self):
        a = row(101, self.roles[0] + ' 新意见')
        b = row(102, self.roles[1] + ' 另一意见')
        reply = row(103, '[Project Lead · 意见处理]\n<!-- v4-pl:101:unbound -->\n已处理。')
        self.assertEqual(poll.pending([a, b, reply]), [(b, 'unbound')])
        self.assertEqual(poll.pending([a, b, dict(reply, id=99)]), [(a, 'unbound'), (b, 'unbound')])

    def test_foreground_receipt_compatible_but_request_mention_is_not_receipt(self):
        advice = row(101, self.roles[0] + ' 新建议')
        request = row(102, '[Project Lead · 请评审] 提及101仍待处理')
        self.assertEqual(poll.pending([advice, request]), [(advice, 'unbound')])
        receipt = row(103, '[Project Lead · 意见处理] 前台处理101；没有通知ACK')
        self.assertEqual(poll.pending([advice, request, receipt]), [])

    def test_orphan_review_still_requires_foreground_reconciliation(self):
        review = row(101, '[Advisor · 评审] ' + 'a' * 40)
        self.assertEqual(poll.pending([review]), [])
        self.assertEqual(poll.review_audit([review])['unhandled'][0]['comment_id'], 101)


class AdvicePollTests(unittest.TestCase):
    setUp = integration.PollTests.setUp
    api = integration.PollTests.api
    pulse = integration.PollTests.pulse

    def test_advice_notifies_and_blocks_continuation_without_post_or_ack(self):
        self.rows = [row(101, '[Advisor · 协作建议] 新意见')]
        with patch.object(poll, 'api', side_effect=self.api), \
                patch.object(poll, 'notify', return_value={'state': 'awaiting_model_ack'}) as notify, \
                patch.object(poll, 'notify_continuation', side_effect=self.pulse), \
                contextlib.redirect_stdout(io.StringIO()):
            poll.main()
        notify.assert_called_once_with(self.base, self.rows[0], 'unbound')
        self.assertEqual(self.pulses, [{'pending_advisor': True, 'unresolved_operations': False}])
        self.assertEqual(json.loads((self.base / 'last-run.json').read_text())['processed'], 0)
        self.assertEqual(list(self.base.glob('**/*.ack.json')), [])

    def test_published_journal_retains_exact_bytes_and_mtime_on_repeated_poll(self):
        operation = 'v4-pl:101:unbound'
        self.rows = [row(101, '[Advisor · 协作建议] 建议'),
                     row(102, '[Project Lead · 意见处理]\n<!-- ' + operation + ' -->')]
        path = self.base / 'operation-preserved.json'
        raw = json.dumps({'key': operation, 'state': 'published', 'comment_id': 102,
                          'reconciled_at': 'original'}, separators=(',', ':')).encode()
        path.write_bytes(raw)
        before = path.stat().st_mtime_ns
        with patch.object(poll, 'api', side_effect=self.api), \
                patch.object(poll, 'notify_continuation', side_effect=self.pulse), \
                contextlib.redirect_stdout(io.StringIO()):
            poll.main()
            poll.main()
        self.assertEqual(path.read_bytes(), raw)
        self.assertEqual(path.stat().st_mtime_ns, before)


if __name__ == '__main__':
    unittest.main()
