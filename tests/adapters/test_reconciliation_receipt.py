"""Original preservation receipt binding; isolated synthetic observations only."""
import copy
import unittest

import test_reconciliation as shared
from framework.local import handoff
from framework.local.storage import atomic_json, fingerprint
from framework.recovery.checkpoint import load_snapshot


class PreservationReceiptTests(unittest.TestCase):
    for _name in ('setUp', 'initial', 'state', 'change', 'result', 'enable', 'event',
                  'claim', 'stop_owned', 'bound', 'start', 'finish', 'prepare_factory',
                  'bind', 'job', 'preserve', 'finished', 'controller', 'recover', 'prepared_recovery'):
        locals()[_name] = getattr(shared.ReconciliationTests, _name)
    del _name
    observer = staticmethod(shared.ReconciliationTests.observer)

    def test_ordinary_checkpoint_cannot_replace_original_preservation_receipt(self):
        job, record = self.finished()
        original = self.preserve(job, record, remaining=['original unfinished work'])
        later = handoff.checkpoint(self.root, job['authority'], 'principal-a',
            completed=['unreviewed replacement narrative'], remaining=['different task'])
        self.assertNotEqual(original['checkpoint_id'], later['checkpoint_id'])
        before = self.store.path.read_bytes(); observations = []
        def observe(request):
            observations.append(request); return self.observer(request)
        with self.assertRaises(ValueError): self.recover(job, record, observe)
        self.assertEqual(observations, [])
        self.assertEqual(before, self.store.path.read_bytes())
        workspace = self.state()['workspaces'][job['authority']['workspace_id']]
        self.assertEqual(workspace['state'], 'unknown')
        self.assertEqual(workspace['checkpoint']['path'], later['path'])
        self.assertTrue((self.root / original['path']).exists())

    def reject_before_observer(self, job, record):
        before = self.store.path.read_bytes(); observations = []
        def observe(request):
            observations.append(request); return self.observer(request)
        with self.assertRaises(ValueError): self.recover(job, record, observe)
        self.assertEqual(observations, [])
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertEqual(self.state()['workspaces'][job['authority']['workspace_id']]['state'], 'unknown')

    def test_later_genuine_preservation_selects_its_exact_receipt_and_narrative(self):
        job, record = self.finished()
        first = self.preserve(job, record, remaining=['first remaining'])
        ordinary = handoff.checkpoint(self.root, job['authority'], 'principal-a', remaining=['ordinary'])
        latest = self.preserve(job, record, op='later-preservation', remaining=['actual remaining'])
        requests = []
        def observe(request): requests.append(request); return self.observer(request)
        result = self.recover(job, record, observe)
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0]['preservation_operation_id'], 'later-preservation')
        self.assertEqual(requests[0]['checkpoint_id'], latest['checkpoint_id'])
        final = load_snapshot(self.root / result['path'], result['manifest_sha256'])
        self.assertEqual(final['context']['remaining'], ['actual remaining'])
        self.assertTrue((self.root / first['path']).exists())
        self.assertTrue((self.root / ordinary['path']).exists())
        before = self.store.path.read_bytes()
        self.assertEqual(result, self.recover(job, record, lambda request: self.fail('replay reobserved')))
        self.assertEqual(before, self.store.path.read_bytes())

    def test_each_receipt_identity_field_must_match_current_preservation(self):
        job, record = self.prepared_recovery(); original = self.state()
        replacements = dict(invocation_id='inv-other', checkpoint_id='checkpoint-other',
            path='.ai-org/checkpoints/other', manifest_sha256='b' * 64, operation_id='other-operation',
            binding='c' * 64, unknown_digest='d' * 64, selection={})
        for field, value in replacements.items():
            state = copy.deepcopy(original)
            state['workspaces'][job['authority']['workspace_id']]['run']['preservations']['preserve']['result'][field] = value
            atomic_json(self.store.path, state)
            with self.subTest(field=field): self.reject_before_observer(job, record)

    def test_receipt_requires_original_committed_operation(self):
        job, record = self.prepared_recovery(); state = self.state()
        state['operations'] = {k: v for k, v in state['operations'].items() if v['action'] != 'provider-checkpoint'}
        atomic_json(self.store.path, state)
        self.reject_before_observer(job, record)

    def test_retargeted_receipt_cannot_inherit_another_narrative(self):
        job, record = self.prepared_recovery()
        later = handoff.checkpoint(self.root, job['authority'], 'principal-a', remaining=['substituted narrative'])
        state = self.state(); saved = state['workspaces'][job['authority']['workspace_id']]['run']['preservations']['preserve']
        previous = copy.deepcopy(saved['result'])
        saved['result'].update(later)
        # Corrupt both synthetic receipt locations to test the separate intent check.
        for operation in state['operations'].values():
            if operation['action'] == 'provider-checkpoint' and operation['result'] == previous:
                operation['result'] = copy.deepcopy(saved['result']); operation['intent'] = fingerprint(saved['result'])
        atomic_json(self.store.path, state)
        self.reject_before_observer(job, record)

    def test_commit_history_change_during_observation_cannot_release(self):
        job, record = self.prepared_recovery(); calls = []
        def observe(request):
            if not calls:
                state = self.state()
                state['operations'] = {k: v for k, v in state['operations'].items() if v['action'] != 'provider-checkpoint'}
                atomic_json(self.store.path, state)
            calls.append(request); return self.observer(request)
        with self.assertRaisesRegex(ValueError, 'preservation commit'): self.recover(job, record, observe)
        self.assertEqual(self.state()['workspaces'][job['authority']['workspace_id']]['state'], 'unknown')

    def test_duplicate_matching_preservation_receipts_are_ambiguous(self):
        job, record = self.prepared_recovery(); state = self.state()
        receipts = state['workspaces'][job['authority']['workspace_id']]['run']['preservations']
        receipts['duplicate'] = copy.deepcopy(receipts['preserve'])
        receipts['duplicate']['result']['operation_id'] = 'duplicate'
        atomic_json(self.store.path, state)
        self.reject_before_observer(job, record)
