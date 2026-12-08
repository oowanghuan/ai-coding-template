"""Prepared pure bytes tests; historical Git fixtures plus synthetic publication captures.

No Git process, network, Store or real publication. Run only in the reviewed
isolated domain. A passing fixture never authenticates a registration or review.
"""
import copy
import hashlib
import json
from pathlib import Path
import unittest

from framework.local.management_amendment import AmendmentError, prepare_amendment
from framework.local.management_registration import create_current_proposal, verify_registration

FIXTURE = Path(__file__).parent / 'fixtures' / 'management-amendment'
REVISION = 'c301581c9e6b91974a39ac11ef4f1ab5e020bbd8'
OBSERVED = '2026-12-08T09:12:04.937046+00:00'
DRAFT_AT, PREPARED_AT = '2026-12-08T09:42:01.071Z', '2026-12-08T09:43:00Z'
CAPTURED_AT, NOW = '2026-12-08T09:43:30Z', '2026-12-08T09:44:00Z'
IDENTITY = 'publication-management-registration-original-fixture.json'
PROJECT = 'oowanghuan/ai-coding-template'
API = 'https://api.github.com/repos/' + PROJECT
ISSUE = 'https://github.com/' + PROJECT + '/issues/3'


def raw(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def canon(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def sha(value):
    return hashlib.sha256(value).hexdigest()


def oid(kind, value):
    return hashlib.sha1(kind.encode() + b' ' + str(len(value)).encode() + b'\0' + value).hexdigest()


def replace_entry(tree, name, identifier=None, mode=None):
    output, at = bytearray(), 0
    while at < len(tree):
        space, nul = tree.index(b' ', at), tree.index(b'\0', at)
        old_mode, old_name, digest = tree[at:space], tree[space + 1:nul], tree[nul + 1:nul + 21]
        if old_name == name:
            old_mode = mode if mode is not None else old_mode
            digest = bytes.fromhex(identifier) if identifier is not None else digest
        output.extend(old_mode + b' ' + old_name + b'\0' + digest)
        at = nul + 21
    return bytes(output)


def new_git(base, ledger, parent=REVISION, unrelated=False, file_mode=b'100644'):
    trees = copy.deepcopy(base['trees'])
    trees['docs/v4'] = replace_entry(trees['docs/v4'], b'V4_WORK_PACKAGES.md', oid('blob', ledger), file_mode)
    if unrelated:
        trees['docs/v4'] = replace_entry(trees['docs/v4'], b'V4_CHARTER.md', 'f' * 40)
    trees['docs'] = replace_entry(trees['docs'], b'v4', oid('tree', trees['docs/v4']))
    trees[''] = replace_entry(trees[''], b'docs', oid('tree', trees['docs']))
    commit = ('tree ' + oid('tree', trees['']) + '\nparent ' + parent + '\nauthor Fixture <fixture@example.invalid> 1796722980 +0000\ncommitter Fixture <fixture@example.invalid> 1796722980 +0000\n\nSynthetic fixed ledger amendment.\n').encode()
    return {'revision': oid('commit', commit), 'observed_at': CAPTURED_AT, 'commit_raw': commit, 'trees': trees, 'ledger_raw': ledger}


class ManagementRegistrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        expected = {'ledger.md': '4e096dbd0aa9c23037f92d9fdcc116417509894100e192b22994f50a1fea029e',
                    'proposal.json': '5b19d26b07f07686fcba46063a639ddc087aec73d2b3017300f7ea3f39e17b27',
                    'commit.raw': 'b5c0e44eb682328771d1fd540878829803c236e8f0a246115096e8687da38717',
                    'root-tree.raw': '201ae067fd758e6beacde3421840722536ac2c7f1ba989ef889d0151c02bcac6',
                    'docs-tree.raw': '876f8cb20549d9d3b8f808453c2cab7908be96b9d68045e94568945e30183d1a',
                    'v4-tree.raw': '9f93071091a16d174dc7b2d6eaa7c58913236425b8a6a612ed41613c28850bcd'}
        data = {name: (FIXTURE / name).read_bytes() for name in expected}
        if any(sha(data[name]) != expected[name] for name in expected):
            raise AssertionError('fixed historical Git/download fixture drift')
        cls.base = {'revision': REVISION, 'observed_at': OBSERVED, 'commit_raw': data['commit.raw'],
                    'trees': {'': data['root-tree.raw'], 'docs': data['docs-tree.raw'], 'docs/v4': data['v4-tree.raw']}, 'ledger_raw': data['ledger.md']}
        cls.original = json.loads(data['proposal.json'])

    def fixture(self, review_header='[Advisor · 评审]\n\n'):
        base = copy.deepcopy(self.base)
        proposal = create_current_proposal(base, self.original['proposed'], DRAFT_AT)['proposal']
        selection = {'format': 'v4-management-selection/1', 'task_id': 'wp303-console-attention',
                     'current_revision': REVISION, 'current_ledger_sha256': sha(base['ledger_raw']),
                     'proposal_sha256': sha(canon(proposal)), 'review_ref': ISSUE + '#issuecomment-1',
                     'goal_contribution': True, 'responsibility_advice': True, 'acceptance_indices': []}
        packet = prepare_amendment(base['ledger_raw'], REVISION, proposal, selection, PREPARED_AT)
        git = new_git(base, packet['amended_ledger'])
        subject_hash = sha(canon({k: v for k, v in selection.items() if k != 'review_ref'}))
        review_body = review_header + '<!-- v4-management-selection-subject:' + subject_hash + ' -->\n\nSynthetic review observation; not actual approval.\n'
        binding = {'format': 'v4-management-registration-binding/1', 'publication_identity': IDENTITY,
                   'task_id': 'wp303-console-attention', 'repository': PROJECT, 'branch': 'v4/coordination-design',
                   'base_revision': REVISION, 'before_ledger_sha256': sha(base['ledger_raw']), 'after_ledger_sha256': sha(packet['amended_ledger']),
                   'proposal_sha256': sha(canon(proposal)), 'selection_sha256': sha(canon(selection)), 'review_ref': selection['review_ref'],
                   'amendment_marker': packet['marker'], 'hash_scheme': 'canonical-json-sortkeys-utf8-sha256',
                   'review_body_sha256': sha(review_body.encode()), 'selection_review_subject_sha256': subject_hash}
        body = '[Project Lead · 意见处理]\n\n' + packet['marker'] + '\n\n<!-- v4-management-registration:v1 -->\n```json\n' + raw({**binding, 'commit': git['revision'], 'registered': False, 'assigned': False, 'accepted': False}).decode() + '\n```\n<!-- /v4-management-registration -->\n'
        intent = {'state': 'push_intent', 'marker': packet['marker'], 'expected_remote_parent': REVISION,
                  'management_binding': binding, 'created_at': '2026-12-08T09:43:10Z', 'subject_sha': git['revision'],
                  'body_sha256': sha(body.encode()), 'read_count': 1, 'body_path': '/opaque/original/journal/body.txt'}
        def comment(identifier, text, time):
            return {'id': identifier, 'body': text, 'issue_url': API + '/issues/3', 'html_url': ISSUE + '#issuecomment-' + str(identifier),
                    'user': {'login': 'oowanghuan'}, 'created_at': time, 'updated_at': time}
        pages = [[comment(1, review_body, '2026-12-08T09:42:30Z'), comment(2, body, '2026-12-08T09:43:20Z')]]
        final = {**copy.deepcopy(intent), 'state': 'published_verified', 'remote_head_verified': git['revision'],
                 'comment_id': 2, 'url': ISSUE + '#issuecomment-2', 'readback_sha256': sha(raw(pages))}
        capture = {'publication_identity': IDENTITY, 'observed_at': CAPTURED_AT, 'git': git,
                   'remote_ref_raw': raw({'ref': 'refs/heads/v4/coordination-design', 'object': {'type': 'commit', 'sha': git['revision'], 'url': API + '/git/commits/' + git['revision']}}),
                   'intent_raw': raw(intent), 'final_raw': raw(final), 'comment_body_raw': body.encode(), 'review_body_raw': review_body.encode(), 'readback_pages_raw': raw(pages)}
        return base, proposal, selection, capture

    def verify(self, f, **kwargs):
        base, p, selection, capture = f
        return verify_registration(base, p, selection, PREPARED_AT, capture, kwargs.get('now', NOW), expected_publication_identity=kwargs.get('identity', IDENTITY))

    def refuse(self, f, code=None, **kwargs):
        result = self.verify(f, **kwargs)
        self.assertNotEqual(result['status'], 'internally_consistent_observations')
        self.assertFalse(result['registered'])
        self.assertFalse(result['retry_permitted'])
        if code:
            self.assertIn(code, result['reason_codes'])
        return result

    def test_producer_matches_actual_p1_download_from_complete_historical_git_objects(self):
        result = create_current_proposal(copy.deepcopy(self.base), copy.deepcopy(self.original['proposed']), DRAFT_AT)
        self.assertEqual(result['proposal'], self.original)
        self.assertEqual(result['status'], 'draft_from_supplied_git_objects')
        self.assertTrue(result['source']['git_objects_consistent'])
        self.assertFalse(result['source']['authenticity_verified'])
        self.assertFalse(result['source']['current_branch_observed'])
        for key in ('registered', 'assigned', 'accepted', 'execution_authorized', 'authority_written', 'source_authenticity_verified'):
            self.assertIs(result[key], False)

    def test_producer_does_not_accept_old_proposal_as_advice_or_rebase_it(self):
        with self.assertRaises(AmendmentError) as captured:
            create_current_proposal(self.base, self.original, DRAFT_AT)
        self.assertEqual(captured.exception.code, 'advice_shape')
        base = copy.deepcopy(self.base)
        base['revision'] = 'b' * 40
        with self.assertRaises(AmendmentError):
            create_current_proposal(base, self.original['proposed'], DRAFT_AT)

    def test_producer_requires_raw_commit_tree_and_blob_not_boolean_hash_claims(self):
        for change in ('commit', 'tree', 'blob', 'missing'):
            base = copy.deepcopy(self.base)
            if change == 'commit':
                base['commit_raw'] += b'corrupt'
            elif change == 'tree':
                base['trees']['docs'] += b'corrupt'
            elif change == 'blob':
                base['ledger_raw'] += b'\n'
            else:
                base['trees'].pop('docs/v4')
            with self.subTest(change=change), self.assertRaises(AmendmentError):
                create_current_proposal(base, self.original['proposed'], DRAFT_AT)

    def test_producer_refuses_future_stale_invalid_time_and_arbitrary_advice_keys(self):
        for now in ('2026-12-08T09:00:00Z', '2026-12-10T09:00:00Z', '2026-12-08T09:43:00+00:99'):
            with self.assertRaises(AmendmentError):
                create_current_proposal(self.base, self.original['proposed'], now)
        advice = copy.deepcopy(self.original['proposed'])
        advice['actor'] = 'someone'
        with self.assertRaises(AmendmentError):
            create_current_proposal(self.base, advice, DRAFT_AT)

    def test_complete_captures_prove_only_internal_consistency_not_registration_authority(self):
        f = self.fixture()
        result = self.verify(f)
        self.assertEqual(result['status'], 'internally_consistent_observations')
        self.assertEqual(result['observed_commit'], f[3]['git']['revision'])
        self.assertEqual(result['source_revision'], REVISION)
        self.assertEqual(result['comment_url'], ISSUE + '#issuecomment-2')
        self.assertEqual(result['original_prepublication_read_count'], 1)
        self.assertEqual(result['observed_readback_count'], 2)
        for key in ('registered', 'assigned', 'accepted', 'execution_authorized', 'authority_written', 'source_authenticity_verified', 'review_authenticity_verified', 'transport_authenticity_verified', 'complete_history_verified', 'current_branch_verified', 'retry_permitted'):
            self.assertIs(result[key], False)
        self.assertNotIn('/opaque/', json.dumps(result))

    def test_verifier_reconstructs_amendment_and_refuses_stale_or_tampered_proposal(self):
        f = self.fixture()
        f[1]['subject']['sourceRevision'] = 'b' * 40
        self.refuse(f, 'stale_source')
        f = self.fixture()
        f[1]['registered'] = True
        self.refuse(f, 'proposal_current_mismatch')
        f = self.fixture()
        f[2]['proposal_sha256'] = 'b' * 64
        self.refuse(f, 'selection_binding')

    def test_commit_parent_tree_path_type_and_duplicate_entries_are_not_hash_only(self):
        f = self.fixture()
        f[3]['git'] = new_git(f[0], f[3]['git']['ledger_raw'], parent='b' * 40)
        self.refuse(f, 'commit_parent')
        f = self.fixture()
        f[3]['git'] = new_git(f[0], f[3]['git']['ledger_raw'], file_mode=b'120000')
        self.refuse(f, 'ledger_blob_binding')
        f = self.fixture()
        commit = f[3]['git']['commit_raw'].replace(b'\nauthor ', ('\nparent ' + REVISION + '\nauthor ').encode())
        f[3]['git']['commit_raw'], f[3]['git']['revision'] = commit, oid('commit', commit)
        self.refuse(f, 'unsupported_commit_header')
        # Duplicate binary names must reject even with a self-consistent tree hash.
        base = copy.deepcopy(self.base)
        old = base['trees']['']
        base['trees'][''] = old + b'40000 docs\0' + bytes.fromhex(oid('tree', base['trees']['docs']))
        commit = base['commit_raw'].replace(oid('tree', old).encode(), oid('tree', base['trees']['']).encode())
        base['commit_raw'], base['revision'] = commit, oid('commit', commit)
        with self.assertRaises(AmendmentError) as caught:
            create_current_proposal(base, self.original['proposed'], DRAFT_AT)
        self.assertEqual(caught.exception.code, 'tree_shape')

    def test_unrelated_tree_entry_change_is_not_a_fixed_ledger_amendment(self):
        f = self.fixture()
        f[3]['git'] = new_git(f[0], f[3]['git']['ledger_raw'], unrelated=True)
        self.refuse(f, 'unrelated_tree_change')

    def test_wrong_after_blob_content_with_valid_git_objects_refuses(self):
        f = self.fixture()
        f[3]['git'] = new_git(f[0], f[3]['git']['ledger_raw'] + b'\nnot prepared\n')
        self.refuse(f, 'amended_ledger_mismatch')

    def test_original_publication_identity_and_intent_must_survive_terminal_journal(self):
        f = self.fixture()
        self.refuse(f, 'publication_identity', identity='publication-new-replacement.json')
        f = self.fixture()
        final = json.loads(f[3]['final_raw'])
        final['management_binding']['publication_identity'] = 'publication-new-replacement.json'
        f[3]['final_raw'] = raw(final)
        self.refuse(f, 'final_binding')
        f = self.fixture()
        final = json.loads(f[3]['final_raw'])
        final['created_at'] = '2026-12-08T09:43:11Z'
        f[3]['final_raw'] = raw(final)
        self.refuse(f, 'journal_identity_or_intent_changed')

    def test_unknown_posting_and_incomplete_journals_never_succeed_or_authorize_retry(self):
        for state in ('posting', 'push_unknown', 'unknown', 'published'):
            f = self.fixture()
            final = json.loads(f[3]['final_raw'])
            final['state'] = state
            f[3]['final_raw'] = raw(final)
            result = self.refuse(f, 'original_journal_not_terminal')
            self.assertEqual(result['status'], 'unknown_or_partial')
        f = self.fixture()
        f[3]['final_raw'] = raw({'state': 'posting'})
        self.assertEqual(self.refuse(f, 'original_journal_not_terminal')['status'], 'unknown_or_partial')
        f = self.fixture()
        final = json.loads(f[3]['final_raw'])
        final.pop('readback_sha256')
        f[3]['final_raw'] = raw(final)
        self.refuse(f, 'journal_shape')

    def test_branch_repository_or_remote_advance_is_not_current_success(self):
        f = self.fixture()
        remote = json.loads(f[3]['remote_ref_raw'])
        remote['ref'] = 'refs/heads/main'
        f[3]['remote_ref_raw'] = raw(remote)
        self.refuse(f, 'remote_ref_shape')
        f = self.fixture()
        remote = json.loads(f[3]['remote_ref_raw'])
        remote['object'].update(sha='b' * 40, url=API + '/git/commits/' + 'b' * 40)
        f[3]['remote_ref_raw'] = raw(remote)
        self.assertEqual(self.refuse(f)['status'], 'stale_observation')
        f = self.fixture()
        remote = json.loads(f[3]['remote_ref_raw'])
        remote['object']['url'] = 'https://api.github.com/repos/other/project/git/commits/' + f[3]['git']['revision']
        f[3]['remote_ref_raw'] = raw(remote)
        self.refuse(f, 'remote_ref_shape')

    def test_exact_body_hash_and_all_pages_raw_hash_are_different_bindings(self):
        f = self.fixture()
        self.assertNotEqual(sha(f[3]['comment_body_raw']), sha(f[3]['readback_pages_raw']))
        final = json.loads(f[3]['final_raw'])
        final['readback_sha256'] = sha(f[3]['comment_body_raw'])
        f[3]['final_raw'] = raw(final)
        self.refuse(f, 'pages_raw_hash')
        f = self.fixture()
        f[3]['comment_body_raw'] += b'\nchanged'
        self.refuse(f, 'comment_body_hash')
        # The header is one standalone record; the same marker inside JSON is data.
        for wrapper in ('duplicate', 'fence', 'quote'):
            f = self.fixture()
            marker = json.loads(f[3]['intent_raw'])['marker']
            body = f[3]['comment_body_raw'].decode()
            replacement = {'duplicate': marker + '\n' + marker + '\n\n',
                           'fence': '```\n' + marker + '\n```\n\n',
                           'quote': '> ' + marker + '\n\n'}[wrapper]
            f[3]['comment_body_raw'] = body.replace(marker + '\n\n', replacement, 1).encode()
            self.refuse(f, 'comment_role_or_marker')

    def test_complete_page_shape_duplicate_ids_and_missing_original_comments_rejected(self):
        f = self.fixture()
        pages = json.loads(f[3]['readback_pages_raw'])
        pages.append([copy.deepcopy(pages[0][0])])
        f[3]['readback_pages_raw'] = raw(pages)
        self.refuse(f, 'duplicate_comment_id')
        for removed, code in ((0, 'review_comment_missing'), (1, 'comment_missing')):
            f = self.fixture()
            pages = json.loads(f[3]['readback_pages_raw'])
            pages[0].pop(removed)
            f[3]['readback_pages_raw'] = raw(pages)
            self.refuse(f, code)
        f = self.fixture()
        f[3]['readback_pages_raw'] = raw(json.loads(f[3]['readback_pages_raw'])[0])
        self.refuse(f, 'readback_pages_shape')

    def test_comment_author_issue_url_identity_and_body_must_match_original_capture(self):
        for key, value in (('issue_url', API + '/issues/16'), ('html_url', ISSUE + '#issuecomment-99'), ('body', 'Edited'), ('user', {'login': 'someone-else'})):
            f = self.fixture()
            pages = json.loads(f[3]['readback_pages_raw'])
            pages[0][1][key] = value
            f[3]['readback_pages_raw'] = raw(pages)
            self.refuse(f, 'comment_readback_binding')

    def test_non_self_referential_review_subject_and_raw_original_review_are_required(self):
        transcript = '[Project Lead · 意见处理]\n\n独立评审转录：guardian_independent_review（由 Project Lead 代发布）\n\n'
        result = self.verify(self.fixture(review_header=transcript))
        self.assertEqual(result['status'], 'internally_consistent_observations')
        self.assertIs(result['review_authenticity_verified'], False)
        self.assertIs(result['registered'], False)
        for header in ('[Owner · 裁定]\n\n', '[Project Lead · 意见处理]\n\n', transcript.replace('guardian_independent_review', 'arbitrary_reviewer'), '[Independent Reviewer · 评审]\n\n'):
            self.refuse(self.fixture(review_header=header), 'review_subject_binding')
        f = self.fixture()
        f[3]['review_body_raw'] = b'[Advisor \xc2\xb7 \xe8\xaf\x84\xe5\xae\xa1]\nGO only'
        self.refuse(f, 'review_subject_binding')
        f = self.fixture()
        pages = json.loads(f[3]['readback_pages_raw'])
        pages[0][0]['body'] += '\nEdited after original capture.'
        f[3]['readback_pages_raw'] = raw(pages)
        self.refuse(f, 'review_comment_binding')
        f = self.fixture()
        final = json.loads(f[3]['final_raw'])
        final['management_binding']['review_body_sha256'] = 'b' * 64
        f[3]['final_raw'] = raw(final)
        self.refuse(f, 'final_binding')

    def test_review_before_preparation_intent_before_comment_and_capture_time_are_checked(self):
        f = self.fixture()
        pages = json.loads(f[3]['readback_pages_raw'])
        pages[0][0]['updated_at'] = '2026-12-08T09:43:05Z'
        f[3]['readback_pages_raw'] = raw(pages)
        self.refuse(f, 'review_comment_time')
        f = self.fixture()
        pages = json.loads(f[3]['readback_pages_raw'])
        pages[0][0]['created_at'] = '2026-12-08T09:41:00Z'
        f[3]['readback_pages_raw'] = raw(pages)
        self.refuse(f, 'review_comment_time')
        f = self.fixture()
        pages = json.loads(f[3]['readback_pages_raw'])
        pages[0][1]['created_at'] = pages[0][1]['updated_at'] = '2026-12-08T09:43:01Z'
        f[3]['readback_pages_raw'] = raw(pages)
        self.refuse(f, 'comment_time')
        for published, verified in (('2026-12-08T09:45:00Z', '2026-12-08T09:46:00Z'), ('2026-12-08T09:43:25Z', '2026-12-08T09:43:24Z')):
            f = self.fixture()
            final = json.loads(f[3]['final_raw'])
            final.update(published_at=published, verified_at=verified)
            f[3]['final_raw'] = raw(final)
            self.refuse(f, 'terminal_journal_time')
        self.refuse(self.fixture(), 'observation_time', now='2026-12-08T09:43:20Z')
        self.assertEqual(self.refuse(self.fixture(), now='2026-12-10T09:44:00Z')['status'], 'stale_observation')

    def test_bounded_raw_json_duplicate_keys_and_malformed_objects_fail_without_dump(self):
        f = self.fixture()
        f[3]['readback_pages_raw'] = b'x' * 4194305
        self.refuse(f, 'capture_size')
        f = self.fixture()
        f[3]['intent_raw'] = f[3]['intent_raw'].replace(b'"state":"push_intent"', b'"state":"push_intent","state":"push_intent"')
        self.refuse(f, 'duplicate_json_key')
        f = self.fixture()
        f[3]['comment_body_raw'] = b'\xff'
        self.refuse(f, 'comment_encoding')
        f = self.fixture()
        f[3]['complete'] = True
        result = self.refuse(f, 'capture_shape')
        self.assertNotIn('amended_ledger', result)
        self.assertNotIn('body', result)

    def test_historical_read_count_is_not_the_later_readback_comment_count(self):
        f = self.fixture()
        result = self.verify(f)
        self.assertEqual(result['status'], 'internally_consistent_observations')
        self.assertEqual(result['original_prepublication_read_count'], 1)
        self.assertEqual(result['observed_readback_count'], 2)
        # Later unrelated public comments can be retained in the same bounded all-pages readback.
        pages = json.loads(f[3]['readback_pages_raw'])
        pages.append([{'id': 3, 'body': 'Later unrelated public event'}])
        f[3]['readback_pages_raw'] = raw(pages)
        final = json.loads(f[3]['final_raw'])
        final['readback_sha256'] = sha(f[3]['readback_pages_raw'])
        f[3]['final_raw'] = raw(final)
        result = self.verify(f)
        self.assertEqual(result['status'], 'internally_consistent_observations')
        self.assertEqual(result['original_prepublication_read_count'], 1)
        self.assertEqual(result['observed_readback_count'], 3)
        f = self.fixture()
        for key in ('intent_raw', 'final_raw'):
            record = json.loads(f[3][key])
            record['read_count'] = 0
            f[3][key] = raw(record)
        self.refuse(f, 'pages_count')

    def test_input_capture_and_returned_proposal_never_share_mutable_state(self):
        f = self.fixture()
        original = copy.deepcopy(f)
        first = self.verify(f)
        self.assertEqual(first, self.verify(f))
        first['display']['status'] = 'Altered returned string'
        self.assertEqual(f, original)
        advice = copy.deepcopy(self.original['proposed'])
        result = create_current_proposal(self.base, advice, DRAFT_AT)
        result['proposal']['proposed']['acceptanceAdditions'].append('Only returned data')
        self.assertEqual(advice, self.original['proposed'])
        self.assertEqual(self.base['revision'], REVISION)


if __name__ == '__main__':
    unittest.main()
