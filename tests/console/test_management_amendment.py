"""Prepared pure-data tests. Run only in the independently admitted test domain.

The two fixtures are exact PUBLIC historical ledger/P1-download bytes, not a
current PMO, Store, external review or execution grant. No Git or network runs.
"""
import copy
import hashlib
import json
from pathlib import Path
import unittest

from framework.local.management_amendment import AmendmentError, prepare_amendment

FIXTURES = Path(__file__).parent / 'fixtures' / 'management-amendment'
REVISION = 'c301581c9e6b91974a39ac11ef4f1ab5e020bbd8'
LEDGER_HASH = '4e096dbd0aa9c23037f92d9fdcc116417509894100e192b22994f50a1fea029e'
PROPOSAL_RAW_HASH = '5b19d26b07f07686fcba46063a639ddc087aec73d2b3017300f7ea3f39e17b27'
NOW = '2026-12-08T09:43:00Z'
TASK = 'wp303-console-attention'
BEGIN = '<!-- v4-continuation-ready:v1 -->'
END = '<!-- /v4-continuation-ready -->'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def parsed(raw):
    text = raw.decode('utf-8')
    body = text.split(BEGIN)[1].split(END)[0].strip()
    return json.loads(body.removeprefix('```json').removesuffix('```').strip())


def replace_plan(raw, plan):
    text = raw.decode('utf-8')
    start = text.index(BEGIN) + len(BEGIN)
    end = text.index(END)
    return (text[:start] + '\n```json\n' + json.dumps(plan, ensure_ascii=False, indent=2) + '\n```\n' + text[end:]).encode('utf-8')


def target(plan):
    return next(row for row in plan['items'] if row['id'] == TASK)


class ManagementAmendmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = (FIXTURES / 'ledger.md').read_bytes()
        raw = (FIXTURES / 'proposal.json').read_bytes()
        if sha(cls.ledger) != LEDGER_HASH or sha(raw) != PROPOSAL_RAW_HASH:
            raise AssertionError('fixed historical fixture drift')
        cls.original_proposal = json.loads(raw)

    def inputs(self, additions=()):
        p = copy.deepcopy(self.original_proposal)
        p['proposed']['acceptanceAdditions'] = list(additions)
        selection = {'format': 'v4-management-selection/1', 'task_id': TASK,
                     'current_revision': REVISION, 'current_ledger_sha256': LEDGER_HASH,
                     'proposal_sha256': sha(canonical(p)),
                     # Explicit synthetic review location; never authenticated by these tests.
                     'review_ref': 'https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-1',
                     'goal_contribution': True, 'responsibility_advice': True, 'acceptance_indices': []}
        return p, selection

    def prepare(self, p=None, selection=None, ledger=None, revision=REVISION, now=NOW):
        if p is None:
            p, selection = self.inputs()
        return prepare_amendment(self.ledger if ledger is None else ledger, revision, p, selection, now)

    def rejects(self, code, p=None, selection=None, ledger=None, revision=REVISION, now=NOW):
        with self.assertRaises(AmendmentError) as captured:
            self.prepare(p, selection, ledger, revision, now)
        self.assertEqual(captured.exception.code, code)
        self.assertEqual(str(captured.exception), code)

    def rebound(self, ledger, p, selection):
        p['subject']['ledgerSha256'] = sha(ledger)
        selection['current_ledger_sha256'] = sha(ledger)
        selection['proposal_sha256'] = sha(canonical(p))

    def flags(self, packet):
        self.assertEqual(packet['status'], 'prepared')
        self.assertEqual(packet['write_status'], 'not_written')
        for key in ('registered', 'assigned', 'accepted', 'execution_authorized', 'authority_written', 'external_review_verified', 'source_observation_verified'):
            self.assertIs(packet[key], False)

    def test_actual_historical_download_prepares_without_claiming_write_or_review(self):
        packet = self.prepare()
        self.flags(packet)
        self.assertEqual(packet['before']['revision'], REVISION)
        self.assertEqual(packet['before']['ledger_sha256'], LEDGER_HASH)
        self.assertEqual(packet['before_task'], target(parsed(self.ledger)))
        self.assertEqual(packet['after_task'], packet['before_task'])
        expected = packet['readback_expectation']
        self.assertEqual(expected['repository'], 'oowanghuan/ai-coding-template')
        self.assertEqual(expected['branch'], 'v4/coordination-design')
        self.assertEqual(expected['ledger_path'], 'docs/v4/V4_WORK_PACKAGES.md')
        self.assertEqual(expected['after_ledger_sha256'], sha(packet['amended_ledger']))
        self.assertIsNone(expected['actual_commit'])
        self.assertIsNone(expected['actual_comment_id'])
        self.assertIs(expected['published'], False)
        self.assertIs(expected['verified'], False)
        self.assertEqual(expected['expected_parent_revision'], REVISION)
        for key in ('actual_parent_revision', 'actual_remote_head', 'actual_comment_body_sha256', 'actual_comment_readback_sha256', 'actual_ledger_readback_sha256'):
            self.assertIsNone(expected[key])
        self.assertEqual(packet['bindings']['hash_scheme'], 'canonical-json-sortkeys-utf8-sha256')
        self.assertNotEqual(packet['bindings']['proposal_sha256'], PROPOSAL_RAW_HASH)

    def test_only_explicit_selected_acceptance_is_appended_exactly(self):
        additions = ['Only original checked bytes qualify.', 'Original request must retain its identity.']
        p, selection = self.inputs(additions)
        selection['acceptance_indices'] = [1]
        packet = self.prepare(p, selection)
        self.assertEqual(packet['after_task']['acceptance'], packet['before_task']['acceptance'] + additions[1:])
        self.assertEqual(packet['task_changes']['acceptance_appended'], additions[1:])
        self.assertNotIn(additions[0], packet['amended_ledger'].decode())
        self.flags(packet)
        # A valid full original list cannot be expanded beyond its schema bound.
        p, selection = self.inputs(['One beyond maximum.'])
        plan = parsed(self.ledger)
        original = target(plan)['acceptance']
        original.extend('Existing bounded criterion ' + str(n) for n in range(256 - len(original)))
        raw = replace_plan(self.ledger, plan)
        p['subject']['originalTask']['acceptance'] = list(original)
        self.rebound(raw, p, selection)
        selection['acceptance_indices'] = [0]
        self.rejects('task_schema', p, selection, ledger=raw)
        # Independent fixture calculation follows the documented task-basis fields.
        p, selection = self.inputs(['New criterion cannot inherit accepted status.'])
        plan = parsed(self.ledger)
        task = target(plan)
        task['status'], task['state'] = 'done', 'accepted'
        basis = []
        for row in sorted(plan['items'], key=lambda value: value['id']):
            basis.append({key: row[key] for key in ('id', 'wp_id', 'status', 'state', 'owner_role', 'authorization_ref', 'authorization_expires_at')})
            basis[-1]['depends_on'] = sorted(row['depends_on'])
            basis[-1]['evidence_refs'] = sorted(set(row['progress']['evidence_refs']))
        plan['goal_review']['task_basis_sha256'] = sha(canonical(basis))
        raw = replace_plan(self.ledger, plan)
        p['subject']['originalTask']['status'] = 'done'
        p['subject']['originalTask']['state'] = 'accepted'
        self.rebound(raw, p, selection)
        selection['acceptance_indices'] = [0]
        self.rejects('acceptance_state_not_open', p, selection, ledger=raw)

    def test_empty_acceptance_choice_does_not_overwrite_or_add_any_criterion(self):
        p, selection = self.inputs(['Not selected; no criterion amendment.'])
        packet = self.prepare(p, selection)
        self.assertEqual(packet['after_task']['acceptance'], packet['before_task']['acceptance'])
        self.assertEqual(packet['task_changes']['acceptance_appended'], [])
        self.assertEqual(packet['pending_note']['acceptance_additions'], [])

    def test_goal_and_role_advice_selection_never_assigns_owner_or_worker(self):
        p, selection = self.inputs()
        selection['responsibility_advice'] = False
        packet = self.prepare(p, selection)
        self.assertEqual(packet['pending_note']['goal_contribution'], p['proposed']['goalContribution'])
        self.assertIsNone(packet['pending_note']['responsibility_advice'])
        self.assertEqual(packet['before_task']['owner_role'], packet['after_task']['owner_role'])
        selection['goal_contribution'], selection['responsibility_advice'] = False, True
        packet = self.prepare(p, selection)
        self.assertIsNone(packet['pending_note']['goal_contribution'])
        self.assertIsNone(packet['pending_note']['goal_reference'])
        self.assertEqual(packet['pending_note']['responsibility_advice'], p['proposed']['responsibilitySuggestion'])
        self.assertIs(packet['pending_note']['assigned'], False)

    def test_other_31_rows_budget_authority_status_progress_and_timestamps_unchanged(self):
        p, selection = self.inputs(['New explicitly selected criterion.'])
        selection['acceptance_indices'] = [0]
        packet = self.prepare(p, selection)
        before, after = parsed(self.ledger), parsed(packet['amended_ledger'])
        self.assertEqual([row for row in before['items'] if row['id'] != TASK], [row for row in after['items'] if row['id'] != TASK])
        for key in ('version', 'batch_id', 'scope_ref', 'authorization_ref', 'control', 'expires_at', 'activation_budget', 'goal_review'):
            self.assertEqual(before[key], after[key])
        old, new = target(before), target(after)
        self.assertEqual({k: v for k, v in old.items() if k != 'acceptance'}, {k: v for k, v in new.items() if k != 'acceptance'})

    def test_only_original_acceptance_span_and_one_inserted_note_change_bytes(self):
        p, selection = self.inputs(['Exact retained acceptance delta.'])
        selection['acceptance_indices'] = [0]
        packet = self.prepare(p, selection)
        old, new = self.ledger.decode(), packet['amended_ledger'].decode()
        original_start, new_start = old.index(BEGIN), new.index(BEGIN)
        self.assertEqual(new[:original_start], old[:original_start])
        inserted = new[original_start:new_start]
        self.assertEqual(inserted.count(packet['marker']), 1)
        stripped = new[:original_start] + new[new_start:]
        def span(text):
            at = text.index('"id": "' + TASK + '"')
            at = text.index('"acceptance":', at) + len('"acceptance":')
            while text[at] in ' \t\r\n':
                at += 1
            _, end = json.JSONDecoder().raw_decode(text, at)
            return at, end
        left, right = span(old)
        after_left, after_right = span(stripped)
        self.assertEqual(left, after_left)
        self.assertEqual(old[:left], stripped[:after_left])
        self.assertEqual(old[right:], stripped[after_right:])
        self.assertEqual(json.loads(stripped[after_left:after_right]), target(parsed(self.ledger))['acceptance'] + p['proposed']['acceptanceAdditions'])

    def test_same_inputs_deterministic_and_output_copies_do_not_mutate_originals(self):
        p, selection = self.inputs(['A selected criterion.'])
        selection['acceptance_indices'] = [0]
        original = copy.deepcopy((p, selection))
        first = self.prepare(p, selection)
        self.assertEqual(first, self.prepare(p, selection))
        first['after_task']['acceptance'].append('Return copy only')
        first['before_task']['owner_role'] = 'Return copy only'
        self.assertEqual((p, selection), original)
        self.assertNotIn('Return copy only', self.prepare(p, selection)['after_task']['acceptance'])

    def test_revision_and_complete_ledger_hash_drift_fail_without_rebase(self):
        p, selection = self.inputs()
        self.rejects('stale_source', p, selection, revision='b' * 40)
        self.rejects('stale_source', p, selection, ledger=self.ledger + b'\n')
        p['subject']['sourceRevision'] = 'b' * 40
        self.rejects('stale_source', p, selection)

    def test_original_task_identity_authority_owner_acceptance_and_progress_tamper_rejected(self):
        mutations = [('id', 'other-task'), ('wpId', 'WP-302'), ('state', 'accepted'), ('ownerRole', 'Other'), ('authorization', {'reference': 'OD-10', 'expiresAt': None}), ('acceptance', ['Replacement']), ('nextAction', 'Replacement'), ('dependencies', ['other-task']), ('progress', {'checkpoint': 'fake', 'milestone': 'fake', 'evidenceRefs': []})]
        for key, value in mutations:
            with self.subTest(key=key):
                p, selection = self.inputs()
                p['subject']['originalTask'][key] = value
                selection['proposal_sha256'] = sha(canonical(p))
                self.rejects('proposal_current_mismatch', p, selection)

    def test_complete_proposal_fixed_fields_refs_extra_missing_and_forged_flags_rejected(self):
        for field in ('registered', 'assigned', 'accepted', 'executionAuthorized', 'authorityWritten', 'providerLive'):
            p, selection = self.inputs()
            p[field] = True
            self.rejects('proposal_current_mismatch', p, selection)
        for mutate in (lambda p: p.update(extra=True), lambda p: p.pop('status'), lambda p: p['registration'].update(status='registered'), lambda p: p['goalReference'].update(href='https://outside.invalid'), lambda p: p['subject'].update(sourceBinding='verified')):
            p, selection = self.inputs()
            mutate(p)
            self.rejects('proposal_current_mismatch', p, selection)

    def test_selection_is_bound_to_exact_canonical_proposal_full_ledger_revision_and_task(self):
        for key, value in [('task_id', 'other-task'), ('current_revision', 'b' * 40), ('current_ledger_sha256', 'b' * 64), ('proposal_sha256', 'b' * 64), ('format', 'other/1')]:
            p, selection = self.inputs()
            selection[key] = value
            self.rejects('selection_binding', p, selection)
        p, selection = self.inputs()
        p['proposed']['goalContribution'] += ' Changed unreviewed advice.'
        self.rejects('selection_binding', p, selection)

    def test_external_review_reference_not_self_attestation_or_new_authority(self):
        for ref in ('GO', 'https://github.com/other/project/issues/3#issuecomment-1', 'https://github.com/oowanghuan/ai-coding-template/issues/3', 'https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-0'):
            p, selection = self.inputs()
            selection['review_ref'] = ref
            self.rejects('review_reference', p, selection)
        p, selection = self.inputs()
        selection['reviewed'] = True
        self.rejects('selection_schema', p, selection)
        packet = self.prepare()
        self.assertIs(packet['external_review_verified'], False)
        self.assertIs(packet['cas']['external_review_required'], True)
        self.assertIs(packet['cas']['unknown_operation_requires_reconciliation'], True)

    def test_selection_flags_strict_boolean_and_empty_noop_rejected(self):
        for key in ('goal_contribution', 'responsibility_advice'):
            p, selection = self.inputs()
            selection[key] = 1
            self.rejects('selection_type', p, selection)
        p, selection = self.inputs()
        selection['goal_contribution'] = selection['responsibility_advice'] = False
        self.rejects('empty_selection', p, selection)

    def test_acceptance_indices_reject_duplicates_wrong_order_bool_and_range(self):
        for indices in ([True], [0, 0], [1, 0], [-1], [2], '0'):
            p, selection = self.inputs(['First new criterion', 'Second new criterion'])
            selection['acceptance_indices'] = indices
            self.rejects('selection_indices', p, selection)
        p, selection = self.inputs(['First new criterion'])
        selection['acceptance_indices'] = [0.0]
        self.rejects('data_type', p, selection)

    def test_duplicate_candidate_or_existing_acceptance_rejected_not_silently_deduplicated(self):
        p, selection = self.inputs(['same', 'same'])
        self.rejects('duplicate_addition', p, selection)
        existing = self.original_proposal['subject']['originalTask']['acceptance'][0]
        p, selection = self.inputs([existing])
        selection['acceptance_indices'] = [0]
        self.rejects('acceptance_already_present', p, selection)

    def test_future_expired_and_invalid_times_are_not_refreshed(self):
        p, selection = self.inputs()
        self.rejects('proposal_time', p, selection, now='2026-12-08T09:41:00Z')
        self.rejects('proposal_time', p, selection, now='2026-12-09T10:00:00Z')
        self.rejects('invalid_time', p, selection, now='2026-02-30T00:00:00Z')
        for invalid in ('2026-12-08T09:43:00+00:99', '2026-12-08T09:43:00+01:99', '2026-12-08T09:43:00+14:01'):
            self.rejects('invalid_time', p, selection, now=invalid)
        p['subject']['sourceObservedAt'] = '2026-12-08T10:00:00Z'
        self.rejects('proposal_time', p, selection)

    def test_duplicate_fragment_json_key_and_malformed_json_fail_closed(self):
        p, selection = self.inputs()
        self.rejects('fragment_count', p, selection, ledger=self.ledger + BEGIN.encode())
        body = self.ledger.replace(b'"version": 2,', b'"version": 2, "version": 2,', 1)
        self.rejects('duplicate_json_key', p, selection, ledger=body)
        self.rejects('ledger_json', p, selection, ledger=self.ledger.replace(b'"version": 2,', b'"version": INVALID,', 1))

    def test_original_unknowns_bad_task_or_goal_basis_cannot_be_overwritten(self):
        for mutate, code in [(lambda plan: target(plan).update(authorization_ref=True), 'task_authority'), (lambda plan: target(plan).update(state='unknown'), 'task_schema'), (lambda plan: plan['items'].pop(), 'task_count'), (lambda plan: plan['goal_review'].update(task_basis_sha256='b' * 64), 'goal_basis')]:
            p, selection = self.inputs()
            plan = parsed(self.ledger)
            mutate(plan)
            raw = replace_plan(self.ledger, plan)
            self.rebound(raw, p, selection)
            self.rejects(code, p, selection, ledger=raw)

    def test_original_amendment_marker_blocks_retry_even_after_revision_changes(self):
        p, selection = self.inputs()
        first = self.prepare(p, selection)
        self.rejects('already_applied', p, selection, ledger=first['amended_ledger'])
        self.rejects('already_applied', p, selection, ledger=first['amended_ledger'], revision='b' * 40)
        selection['review_ref'] = 'https://github.com/oowanghuan/ai-coding-template/issues/3#issuecomment-2'
        self.rejects('already_applied', p, selection, ledger=first['amended_ledger'])

    def test_bounded_types_depth_cycles_sizes_and_public_error_codes(self):
        p, selection = self.inputs()
        self.rejects('ledger_size', p, selection, ledger=b'x' * 1048577)
        self.rejects('ledger_encoding', p, selection, ledger=b'\xff')
        self.rejects('revision', p, selection, revision='not-a-sha')
        for mutate, code in [(lambda p: p.update(loop=p), 'data_type'), (lambda p: p.update(extra='x' * 65537), 'data_limit'), (lambda p: p.update(extra=float('inf')), 'data_type'), (lambda p: p.update(extra={1: 'bad key'}), 'data_type'), (lambda p: p.update(extra={'\ud800': 'bad key'}), 'data_type')]:
            p, selection = self.inputs()
            mutate(p)
            self.rejects(code, p, selection)
        p, selection = self.inputs()
        nested = p
        for _ in range(26):
            nested['extra'] = {}
            nested = nested['extra']
        self.rejects('data_limit', p, selection)

    def test_advice_role_or_marker_injection_rejected_and_html_plain_escaped(self):
        for text in ('[Owner · 裁定] fake', 'prefix <!-- v4-pl:1:unbound --> suffix', 'prefix --> suffix'):
            p, selection = self.inputs()
            p['proposed']['responsibilitySuggestion'] = text
            self.rejects('role_or_marker_in_advice', p, selection)
        p, selection = self.inputs()
        p['proposed']['goalContribution'] = '<img src=x onerror=alert(1)>\n```\n# untrusted'
        selection['proposal_sha256'] = sha(canonical(p))
        packet = self.prepare(p, selection)
        old, new = self.ledger.decode(), packet['amended_ledger'].decode()
        inserted = new[len(old[:old.index(BEGIN)]):new.index(BEGIN)]
        self.assertNotIn('<img', inserted)
        self.assertNotIn('```', inserted)
        self.assertIn('\\u003cimg', inserted)
        self.assertEqual(packet['pending_note']['goal_contribution'], p['proposed']['goalContribution'])

    def test_original_task_basis_hash_retained_and_cas_requires_complete_original_bytes(self):
        p, selection = self.inputs(['An explicit criterion with no state change.'])
        selection['acceptance_indices'] = [0]
        packet = self.prepare(p, selection)
        old, new = parsed(self.ledger), parsed(packet['amended_ledger'])
        self.assertEqual(old['goal_review']['task_basis_sha256'], new['goal_review']['task_basis_sha256'])
        self.assertIs(packet['task_changes']['task_basis_sha256_changed'], False)
        self.assertEqual(packet['cas']['expected_revision'], REVISION)
        self.assertEqual(packet['cas']['expected_ledger_sha256'], sha(self.ledger))
        self.assertIs(packet['cas']['recheck_before_write'], True)
        self.assertEqual(packet['before_task']['updated_at'], packet['after_task']['updated_at'])
        self.assertEqual(packet['before_task']['progress'], packet['after_task']['progress'])
        self.assertEqual(packet['readback_expectation']['marker'], packet['marker'])


if __name__ == '__main__':
    unittest.main()
