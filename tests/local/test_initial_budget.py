"""Prepared NOT_RUN: initial budget registration in an owned installed Store.

Only a future independently reviewed isolated harness may select these methods.
Decision references and deliberate history edits below are synthetic test data,
not Owner approvals, provider capacity observations or production admission.
"""
import copy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import test_lite_intake as fixture
from framework.core.protocol import load_json
from framework.lite.native_task import PROFILE, REQUEST
from framework.local.intake import plan_document_task
from framework.local.runner import git
from framework.local.storage import atomic_json, fingerprint
from framework.local.store import Store, envelope, shape

ROOT = Path(__file__).resolve().parents[2]
ACTION = 'register-initial-budget'


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires independent exact isolation; NOT RUN')
class InitialBudgetTests(unittest.TestCase):
    def setUp(self):
        fixture.LiteIntakeTests.setUp(self)
        self.store = Store(self.root)
        self.payload = dict(store_id=self.state()['store_id'], project_id=self.state()['snapshot']['project']['id'],
                            budget='available', decision_ref='synthetic-owner:initial-budget-decision')

    def state(self):
        return self.store.inspect()['state']

    def register(self, payload=None, *, actor='fixture-owner', revision=None, operation='initial-budget', **kwargs):
        return self.store.change(ACTION, self.payload if payload is None else payload, actor,
            self.state()['revision'] if revision is None else revision, operation, **kwargs)

    def test_real_installed_unknown_budget_changes_only_status_and_original_receipt(self):
        before = self.state()
        self.assertEqual(before['snapshot']['project']['budget'], 'unknown')
        result = self.register()
        after = self.state()
        expected = copy.deepcopy(before)
        expected['revision'] += 1
        expected['snapshot']['project']['revision'] += 1
        expected['snapshot']['project']['budget'] = 'available'
        expected['operations']['initial-budget'] = result['operation']
        self.assertEqual(after, expected)
        self.assertEqual(result['operation']['intent'], fingerprint(dict(action=ACTION, payload=self.payload, actor='fixture-owner')))
        observed = result['operation']['result']
        self.assertEqual(observed['decision_ref'], self.payload['decision_ref'])
        self.assertEqual(observed['previous_budget'], 'unknown')
        self.assertFalse(observed['execution_authorized'])
        self.assertFalse(observed['worker_started'])
        self.assertFalse(observed['fees_incurred'])
        self.assertEqual(observed['task_grants_created'], 0)

    def test_initial_budget_does_not_replace_separate_native_task_authorization(self):
        self.register()
        sample = load_json(ROOT / 'examples/protocol/in-progress.json')
        worker = copy.deepcopy(sample['workers'][0])
        worker.update(role_refs=['role-owner'], capabilities=['code'], state='available')
        provider = next(p for p in sample['providers'] if p['id'] == worker['provider_ref'])
        host = next(h for h in sample['hosts'] if h['id'] == worker['host_ref'])
        session = next(s for s in sample['sessions'] if s['worker_ref'] == worker['id'])
        self.store.change('register-worker', dict(worker=worker, provider=provider, host=host, session=session),
                          'fixture-owner', self.state()['revision'], 'fixture-resource')
        draft = plan_document_task(self.root, copy.deepcopy(REQUEST), task_profile=PROFILE)
        self.store.change('register-native-task', draft, 'fixture-owner', self.state()['revision'], 'original-native-register')
        state = self.state()
        self.assertEqual(state['snapshot']['authorizations'], [])
        self.assertEqual(state['snapshot']['assignments'], [])
        request = dict(registration_operation_id='original-native-register', draft=draft,
            work_package_sha256=fingerprint(draft['work_package']), work_package_revision=0,
            decision_ref='synthetic-owner:separate-finite-task-decision',
            expires_at=(datetime.now(timezone.utc) + timedelta(minutes=10)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            environment_refs=[host['id']], confirmed_risk='medium')
        approved = self.store.change('authorize-native-task', request, 'fixture-owner', state['revision'], 'original-native-grant')
        grant = next(g for g in self.state()['snapshot']['authorizations']
                     if g['id'] == approved['operation']['result']['authorization_ref'])
        self.assertEqual(grant['decision_ref'], request['decision_ref'])
        self.assertNotEqual(grant['decision_ref'], self.payload['decision_ref'])
        self.assertEqual(self.state()['snapshot']['assignments'], [])
        self.assertEqual(self.state()['deliveries'], {})

    def test_non_owner_cannot_register_or_impersonate_actor_in_payload(self):
        before = self.store.path.read_bytes()
        with self.assertRaises(ValueError):
            self.register(actor='not-owner')
        with self.assertRaises(ValueError):
            self.register(dict(self.payload, actor='fixture-owner'))
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_exact_shape_and_field_types_are_required_without_authority_changes(self):
        malformed = [None, [], {}, dict(self.payload, budget=True), dict(self.payload, decision_ref=1),
                     dict(self.payload, decision_ref=''), dict(self.payload, decision_ref='  '),
                     dict(self.payload, decision_ref='x\x00y'), dict(self.payload, decision_ref='x' * 2049),
                     dict(self.payload, budget='exhausted'), dict(self.payload, amount=100),
                     {k: v for k, v in self.payload.items() if k != 'decision_ref'}]
        before = self.store.path.read_bytes()
        for payload in malformed:
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                self.store.change(ACTION, payload, 'fixture-owner', 0, 'invalid')
            self.assertEqual(self.store.path.read_bytes(), before)

    def test_original_store_and_project_identity_must_both_match(self):
        before = self.store.path.read_bytes()
        for field in ('store_id', 'project_id'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.register(dict(self.payload, **{field: 'wrong-original'}))
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_strict_revision_rejects_bool_float_negative_and_stale_values(self):
        before = self.store.path.read_bytes()
        for revision in (False, True, 0.0, '0', -1, 1):
            with self.subTest(revision=revision), self.assertRaises(ValueError):
                self.register(revision=revision)
            self.assertEqual(self.store.path.read_bytes(), before)

    def test_before_commit_failure_preserves_original_unknown_and_allows_same_original_request(self):
        before = self.store.path.read_bytes()
        def fail(point):
            if point == 'before_commit':
                raise OSError('synthetic before-commit failure')
        with self.assertRaises(OSError):
            self.register(fault=fail)
        self.assertEqual(self.store.path.read_bytes(), before)
        result = self.register(revision=0)
        self.assertFalse(result['replayed'])
        self.assertEqual(len(self.state()['operations']), 1)

    def test_lost_response_replays_original_receipt_without_new_budget_or_decision(self):
        def fail(point):
            if point == 'after_commit':
                raise OSError('synthetic lost committed response')
        with self.assertRaises(OSError):
            self.register(fault=fail)
        before = self.store.path.read_bytes()
        result = self.register(revision=0)
        self.assertTrue(result['replayed'])
        self.assertEqual(self.store.path.read_bytes(), before)
        with self.assertRaises(ValueError):
            self.register(dict(self.payload, decision_ref='different-decision'), revision=0)
        with self.assertRaises(ValueError):
            self.register(operation='replacement-operation')
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_historical_replay_cannot_restore_later_exhaustion_or_erase_pause(self):
        original = self.register()['operation']
        state = self.state()
        state['snapshot']['project'].update(budget='exhausted', paused=True)
        # Simulate a later independently recorded exhaustion, not a product setter.
        atomic_json(self.store.path, state)
        before = self.store.path.read_bytes()
        replay = self.register(revision=0)
        self.assertTrue(replay['replayed'])
        self.assertEqual(replay['operation'], original)
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual(self.state()['snapshot']['project']['budget'], 'exhausted')

    def test_exhausted_available_and_paused_states_never_initially_reset(self):
        original = self.state()
        for budget, paused in (('exhausted', False), ('available', False), ('unknown', True)):
            state = copy.deepcopy(original)
            state['snapshot']['project'].update(budget=budget, paused=paused)
            atomic_json(self.store.path, state)
            before = self.store.path.read_bytes()
            with self.subTest(budget=budget, paused=paused), self.assertRaises(ValueError):
                self.register()
            self.assertEqual(self.store.path.read_bytes(), before)

    def test_previous_initial_receipt_prevents_reset_even_if_budget_is_unknown_again(self):
        self.register()
        state = self.state()
        state['snapshot']['project']['budget'] = 'unknown'
        atomic_json(self.store.path, state)
        before = self.store.path.read_bytes()
        with self.assertRaises(ValueError):
            self.register(operation='another-initial-registration')
        self.assertEqual(self.store.path.read_bytes(), before)

    def history(self, mode):
        """Valid imported fixture history; no real provider or grant issued."""
        sample = load_json(ROOT / 'examples/protocol/in-progress.json')
        sample['assignments'] = []; sample['checkpoints'] = []
        wp = sample['work_packages'][0]
        wp.update(state='planned', assignment_ref=None, checkpoint_ref=None,
                  baseline_sha=git(self.root, 'rev-parse', 'HEAD').decode().strip())
        sample['workers'][0]['state'] = 'available'
        state = envelope(sample)
        atomic_json(self.store.path, state)
        worker = sample['workers'][0]
        if mode != 'authorization':
            session = next(s for s in sample['sessions'] if s['worker_ref'] == worker['id'])
            credential = self.store.change('claim', dict(wp_id=wp['id'], worker_id=worker['id'],
                session_id=session['id'], lease_seconds=300), worker['principal'], 0, 'historical-claim')['operation']['result']
            state = self.state()
            if mode == 'unknown':
                state['workspaces'][credential['workspace_id']].update(state='unknown',
                    run={'unknown_operations': ['original-unknown-external-effect']})
        state['snapshot']['project']['budget'] = 'unknown'
        shape(state)  # Refusal must reach the action, not fail on malformed Store JSON.
        atomic_json(self.store.path, state)
        return dict(store_id=state['store_id'], project_id=state['snapshot']['project']['id'],
                    budget='available', decision_ref='synthetic-owner:invalid-reset'), state['snapshot']['project']['owner_principals'][0]

    def test_existing_authorization_reserved_assignment_and_unknown_effects_are_retained(self):
        for mode in ('authorization', 'assignment', 'unknown'):
            payload, owner = self.history(mode)
            before = self.store.path.read_bytes()
            with self.subTest(mode=mode), patch.object(Store, '_expire', side_effect=AssertionError('must not expire history')):
                with self.assertRaises(ValueError):
                    self.register(payload, actor=owner, operation='initial-on-history')
            self.assertEqual(self.store.path.read_bytes(), before)
