"""Real Git/Store/fixed-child integration, exclusively inside fresh outer A01."""
import base64
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import test_task_authorization as fixture
from framework.core.protocol import load_json
from framework.lite import delivery
from framework.local.runner import prepare
from framework.local.storage import atomic_json
from scripts.run_worker_demo import make_quality_subject

ROOT = Path(__file__).resolve().parents[2]
CONTENT = b'Welcome to a project with an explicit delivery boundary.\n'


@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT') == '1', 'requires A01')
class DeliveryTests(unittest.TestCase):
    state = fixture.AuthorizationTests.state
    reset_before = fixture.AuthorizationTests.reset_before
    request = fixture.AuthorizationTests.request

    def setUp(self):
        fixture.AuthorizationTests.setUp(self)
        authorization = self.request()
        self.change('authorize-document-task', authorization, 'fixture-owner', 'authorized')
        sample = load_json(ROOT / 'examples/protocol/in-progress.json')
        worker = copy.deepcopy(sample['workers'][0])
        worker.update(principal='document-author', role_refs=['role-owner'], capabilities=['spec'], state='available')
        provider = next(row for row in sample['providers'] if row['id'] == worker['provider_ref'])
        session = next(row for row in sample['sessions'] if row['worker_ref'] == worker['id'])
        self.change('register-worker', dict(worker=worker, provider=provider,
            host=self.state()['snapshot']['hosts'][0], session=session), 'fixture-owner', 'worker')
        self.wp_id = self.draft['work_package']['id']
        self.credentials = self.change('claim', dict(wp_id=self.wp_id, worker_id=worker['id'],
            session_id=session['id'], lease_seconds=180), 'document-author', 'claim')
        prepare(self.root, self.credentials, 'document-author', self.state()['revision'], 'prepare')
        workspace = self.state()['workspaces'][self.credentials['workspace_id']]
        self.workspace = self.root / workspace['path']
        self.artifact = self.workspace / 'docs/welcome.md'
        self.change('run-begin', dict(self.credentials, path='docs/welcome.md',
            content_sha256=delivery.digest(CONTENT)), 'document-author', 'fixed-child')
        # Fixed child inherits A01. It is explicitly synthetic, with no provider,
        # arbitrary command, network, tool call or independent acceptance claim.
        argv = [sys.executable, '-I', '-B', '-S', '-c',
                'from pathlib import Path; Path("docs/welcome.md").write_bytes(' + repr(CONTENT) + ')']
        child = subprocess.Popen(argv, cwd=self.workspace, env=dict(PATH='/usr/bin:/bin',
            HOME=os.environ['HOME'], TMPDIR=os.environ['TMPDIR']), stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        marker = dict(self.state()['workspaces'][workspace['id']]['run'], state='running',
            pid=child.pid, backend='fixed-synthetic-demo', evidence_level='synthetic_fixture', unknown_operations=[])
        self.store.workspace_phase(self.credentials, 'document-author', 'launching', 'running', run=marker)
        stdout, stderr = child.communicate(timeout=10)
        self.assertEqual(child.returncode, 0, stderr)
        marker.update(state='finished', exit_code=child.returncode)
        self.store.workspace_phase(self.credentials, 'document-author', 'running', 'finished', run=marker)
        submission = dict(self.credentials, path='docs/welcome.md', sha256=delivery.digest(CONTENT))
        self.change('submit', submission, 'document-author', 'submit')
        self.change('release', self.credentials, 'document-author', 'release')
        self.export_request = dict(registration=dict(operation_id='registered', payload=self.draft),
            authorization=dict(operation_id='authorized', payload=authorization),
            submission=dict(operation_id='submit', payload=submission))
        self.child_evidence = dict(argv=argv, pid=child.pid, exit_code=child.returncode,
            stdout=stdout.decode(), stderr=stderr.decode(), provider_live=False, evidence_level='synthetic_fixture')
        self.before = self.state_path.read_bytes()

    def change(self, action, payload, actor, operation):
        return self.store.change(action, payload, actor, self.state()['revision'], operation)['operation']['result']

    def export(self, request=None):
        return delivery.extract_document_delivery(self.root, self.export_request if request is None else request)

    def test_complete_journey_and_cli_export_without_acceptance_or_authority_write(self):
        captured = self.export()
        self.assertEqual(captured['delivery_bytes'], CONTENT)
        binding = captured['binding']
        self.assertEqual(binding['format'], 'worker-delivery-binding/1')
        self.assertEqual(binding['wp_id'], self.wp_id)
        self.assertEqual(binding['path'], 'docs/welcome.md')
        self.assertEqual(binding['submit_operation_id'], 'submit')
        self.assertEqual(binding['authority_sha256'], delivery.digest(self.before))
        request_path = self.root.parent / 'export-request.json'
        request_path.write_text(json.dumps(self.export_request))
        argv = [sys.executable, '-B', '-S', str(ROOT / 'scripts/v4_lite.py'), 'export-delivery',
                '--root', str(self.root), '--input', str(request_path)]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(base64.b64decode(output['content_base64']), CONTENT)
        self.assertEqual(output['binding'], binding)
        self.assertFalse(output['engineering_accepted'])
        self.assertFalse(output['provider_live'])
        self.assertFalse(output['authority_written'])
        self.assertEqual(self.before, self.state_path.read_bytes())
        # Consume the actual existing capsule contract, using a real separate
        # Git commit. This checks compatibility only: no oracle, signature or
        # independent Gate result is manufactured by the delivery exporter.
        capsule_root = self.root.parent / 'capsule'; capsule_root.mkdir()
        capsule = make_quality_subject(capsule_root, self.root.parent / 'capsule-git', captured)
        self.assertEqual((capsule_root / 'subject/artifact.txt').read_bytes(), CONTENT)
        self.assertEqual(json.loads((capsule_root / 'subject/delivery-binding.json').read_bytes()), binding)
        self.assertEqual(capsule['manifest']['artifact.txt']['sha256'], delivery.digest(CONTENT))
        self.assertNotEqual(capsule['subject']['commit'], self.draft['context']['baseline_sha'])
        self.assertEqual(capsule['subject']['manifest_sha256'], delivery.digest(
            json.dumps(capsule['manifest'], sort_keys=True, separators=(',', ':')).encode()))
        if os.environ.get('V4_LITE_DELIVERY_EVIDENCE'):
            evidence = Path(os.environ['V4_LITE_DELIVERY_EVIDENCE']); evidence.mkdir(parents=True, exist_ok=True)
            for name, data in [('request.json', self.export_request), ('export.json', output),
                               ('child.json', self.child_evidence), ('authority.json', self.state()),
                               ('collector-capsule.json', capsule),
                               ('interaction.json', dict(argv=argv, exit_code=result.returncode,
                                  stderr=result.stderr, authority_bytes_unchanged=True, independent_gate_run=False))]:
                (evidence / name).write_text(json.dumps(data, indent=2) + '\n')

    def test_changed_request_or_unknown_operation_cannot_reuse_receipt(self):
        for name in ('registration', 'authorization', 'submission'):
            request = copy.deepcopy(self.export_request)
            request[name]['payload']['unexpected'] = 'changed'
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'intent mismatch'):
                self.export(request)
        request = copy.deepcopy(self.export_request); request['submission']['operation_id'] = 'missing'
        with self.assertRaises(ValueError): self.export(request)
        self.assertEqual(self.before, self.state_path.read_bytes())

    def test_changed_artifact_symlink_hardlink_and_parent_symlink_rejected(self):
        self.artifact.write_bytes(b'different')
        with self.assertRaises(ValueError): self.export()
        self.artifact.write_bytes(CONTENT)
        original = self.artifact.with_name('original.md'); self.artifact.rename(original)
        self.artifact.symlink_to(original)
        with self.assertRaises((ValueError, OSError)): self.export()
        self.artifact.unlink(); os.link(original, self.artifact)
        with self.assertRaises((ValueError, OSError)): self.export()
        self.artifact.unlink(); original.rename(self.artifact)
        docs = self.workspace / 'docs'; moved = self.workspace / 'moved'; docs.rename(moved); docs.symlink_to(moved)
        with self.assertRaises((ValueError, OSError)): self.export()

    def test_stale_current_definition_epoch_receipt_and_unknown_execution_rejected(self):
        original = self.state()
        def current_wp(state): return next(w for w in state['snapshot']['work_packages'] if w['id'] == self.wp_id)
        mutations = [lambda s: current_wp(s).update(positive_criteria=['weakened']),
            lambda s: s['snapshot']['project'].update(authority_epoch=2),
            lambda s: s['snapshot']['authorizations'][-1].update(state='revoked'),
            lambda s: s['snapshot']['project'].update(paused=True),
            lambda s: s['operations']['submit'].update(intent='0'*64),
            lambda s: s['operations']['submit']['result'].update(accepted=True),
            lambda s: s['workspaces'][self.credentials['workspace_id']]['run'].update(unknown_operations=['unknown']),
            lambda s: s['workspaces'][self.credentials['workspace_id']]['run'].update(backend='external'),
            lambda s: s['deliveries'][self.wp_id].update(path='../welcome.md')]
        for index, mutate in enumerate(mutations):
            state = copy.deepcopy(original); mutate(state); atomic_json(self.state_path, state)
            with self.subTest(index=index), self.assertRaises((ValueError, OSError, KeyError)): self.export()

    def test_expiration_during_capture_rejected(self):
        expiry = self.export_request['authorization']['payload']['expires_at']
        actual = delivery.now()
        with patch.object(delivery, 'now', side_effect=[actual, expiry]), self.assertRaisesRegex(ValueError, 'expired'):
            self.export()

    def test_artifact_changes_between_reads_rejected(self):
        read = delivery.regular; changed = [False]
        def mutate(path, limit):
            data = read(path, limit)
            if Path(path) == self.artifact and not changed[0]:
                changed[0] = True; self.artifact.write_bytes(b'changed after first read')
            return data
        with patch.object(delivery, 'regular', side_effect=mutate), self.assertRaisesRegex(ValueError, 'artifact changed'):
            self.export()

    def test_authority_changes_without_revision_bump_during_capture_rejected(self):
        read = delivery.regular; changed = [False]
        def mutate(path, limit):
            data = read(path, limit)
            if Path(path) == self.artifact and not changed[0]:
                changed[0] = True
                state = self.state(); state['snapshot']['project']['paused'] = True; atomic_json(self.state_path, state)
            return data
        with patch.object(delivery, 'regular', side_effect=mutate), self.assertRaisesRegex(ValueError, 'authority changed'):
            self.export()

    def test_duplicate_json_and_linked_input_rejected_by_cli(self):
        request_path = self.root.parent / 'bad-input.json'; request_path.write_text('{"registration":1,"registration":2}')
        argv = [sys.executable, '-B', '-S', str(ROOT / 'scripts/v4_lite.py'), 'export-delivery',
                '--root', str(self.root), '--input', str(request_path)]
        result = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 2); self.assertIn('duplicate JSON key', result.stderr)
        other = request_path.with_name('link.json'); request_path.rename(other); request_path.symlink_to(other)
        result = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 2)
