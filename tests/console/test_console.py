"""Execute front-end JS only inside the reviewed A01 outer sandbox."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[2]


class ConsoleTests(unittest.TestCase):
    def test_real_store_attention_sources_and_reported_consistency(self):
        import test_lifecycle as fixtures
        from framework.local.storage import atomic_json
        fixture=fixtures.LifecycleTests('runTest')
        try:
            fixture.setUp();fixture.initial();fixture.enable();credentials=fixture.claim('a')
            fixture.result('revoke',{'assignment_id':credentials['assignment_id'],'reason':'synthetic attention fixture'})
            state=fixture.state();snapshot=state['snapshot'];wp=snapshot['work_packages'][0];assignment=snapshot['assignments'][0]
            # Trusted synthetic fixture seeding; Store.inspect validates/reads
            # the actual authority file. No native stop or recovery is claimed.
            snapshot['project'].update(paused=True,budget='unknown')
            wp.update(blocking_conditions=['Review original scope before continuing'],checkpoint_ref='checkpoint-attention')
            assignment['last_checkpoint']='checkpoint-attention'
            snapshot['checkpoints'].append(dict(id='checkpoint-attention',wp_ref=wp['id'],wp_revision=wp['revision'],
                role_ref=wp['accountable_role'],authorization_ref=wp['authorization_ref'],assignment_ref=assignment['id'],
                lease_expires_at=assignment['lease_expires_at'],created_at=fixtures.AT,spec_refs=wp['spec_refs'],
                baseline_sha=wp['baseline_sha'],last_valid_commit=wp['baseline_sha'],uncommitted=[],completed=[],remaining=['Reconcile'],
                evidence_refs=[],decision_refs=[],blockers=[],unknown_operations=[dict(id='operation-attention',
                    intent='PRIVATE_UNKNOWN_PAYLOAD',reconciliation='PRIVATE_RECONCILIATION')],next_actions=['Inspect original evidence']))
            atomic_json(fixture.store.path,state)
            observed=fixture.store.inspect(at=fixtures.AT)
            self.assertEqual(observed['consistency_errors'],[])
            state['snapshot']['work_packages'][1]['implementer']='unregistered-principal'
            atomic_json(fixture.store.path,state)
            inconsistent=fixture.store.inspect(at=fixtures.AT)
            self.assertTrue(inconsistent['consistency_errors'])
            original=fixture.store.path.read_bytes()
            with tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/'attention.json';path.write_text(json.dumps({'observed':observed,'inconsistent':inconsistent}))
                result=subprocess.run([os.environ['V4_TEST_JS'],'--std',str(ROOT/'tests/console/store_attention_checks.js'),
                    str(ROOT/'apps/resource-console'),str(path)],capture_output=True,text=True,timeout=30)
                if os.environ.get('V4_CONSOLE_EVIDENCE'):
                    destination=Path(os.environ['V4_CONSOLE_EVIDENCE']);destination.mkdir(exist_ok=True)
                    (destination/'store-attention-input.json').write_bytes(path.read_bytes())
                    (destination/'store-attention-result.json').write_text(json.dumps(dict(argv=result.args,
                        exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr,authority_unchanged=fixture.store.path.read_bytes()==original),indent=2))
            print(result.stdout,end='',flush=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(fixture.store.path.read_bytes(),original)
        finally:
            fixture.doCleanups()

    def test_real_store_inspection_before_and_after_shared_quota_event(self):
        import test_lifecycle as fixtures
        fixture=fixtures.LifecycleTests('runTest')
        try:
            fixture.setUp(); fixture.initial(); fixture.enable(resource={'agent_tool':'custom-tool','model_provider':'custom-provider'})
            before=fixture.store.inspect(at=fixtures.AT)
            fixture.event('a','quota_limited')
            after=fixture.store.inspect(at=fixtures.AT)
            original=fixture.store.path.read_bytes()
            with tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/'observations.json';path.write_text(json.dumps({'before':before,'after':after}))
                result=subprocess.run([os.environ['V4_TEST_JS'],'--std',str(ROOT/'tests/console/store_checks.js'),
                    str(ROOT/'apps/resource-console'),str(path)],capture_output=True,text=True,timeout=30)
            print(result.stdout,end='',flush=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertTrue(json.loads(result.stdout)['actual_store_projection'])
            self.assertEqual(fixture.store.path.read_bytes(),original)
        finally:
            fixture.doCleanups()

    def test_actual_javascript_model_and_interaction_handlers(self):
        self.assertEqual(os.environ.get('V4_OUTER_SEATBELT'), '1')
        result = subprocess.run([os.environ['V4_TEST_JS'], '--std',
            str(ROOT/'tests/console/bootstrap.js'), str(ROOT/'tests/console/console_checks.js'),
            str(ROOT/'apps/resource-console')], capture_output=True, text=True, timeout=30)
        print(result.stdout, end='', flush=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual(receipt['console_checks'], 25)
        self.assertEqual(receipt['failed'], 0)

    def test_attention_projection_and_read_only_interactions(self):
        self.assertEqual(os.environ.get('V4_OUTER_SEATBELT'), '1')
        result=subprocess.run([os.environ['V4_TEST_JS'],'--std',str(ROOT/'tests/console/bootstrap.js'),
            str(ROOT/'tests/console/attention_checks.js'),str(ROOT/'apps/resource-console')],
            capture_output=True,text=True,timeout=30)
        print(result.stdout,end='',flush=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        receipt=next(json.loads(line) for line in result.stdout.splitlines() if line.startswith('{"attention_checks"'))
        self.assertEqual(receipt['attention_checks'],16)
        self.assertEqual(receipt['failed'],0)

    def test_bounded_task_flow_client_and_form_handlers(self):
        # Prepared only. The flag is not admission for the current failed M5 A01.
        self.assertEqual(os.environ.get('V4_OUTER_SEATBELT'), '1')
        result = subprocess.run([os.environ['V4_TEST_JS'], '--std',
            str(ROOT/'tests/console/bootstrap.js'), str(ROOT/'tests/console/flow_checks.js'),
            str(ROOT/'apps/resource-console')], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual(receipt['flow_checks'], 20)
        self.assertEqual(receipt['failed'], 0)

    def test_fixed_local_bridge_fetch_and_original_client_reconciliation(self):
        # Prepared only; future harness must admit this exact runtime separately.
        self.assertEqual(os.environ.get('V4_OUTER_SEATBELT'), '1')
        result = subprocess.run([os.environ['V4_TEST_JS'], '--std',
            str(ROOT/'tests/console/bootstrap.js'), str(ROOT/'tests/console/bridge_checks.js'),
            str(ROOT/'apps/resource-console')], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual(receipt['bridge_checks'], 16)
        self.assertEqual(receipt['failed'], 0)

    def test_quality_client_and_unverified_report_labels(self):
        self.assertEqual(os.environ.get('V4_OUTER_SEATBELT'), '1')
        result = subprocess.run([os.environ['V4_TEST_JS'], '--std',
            str(ROOT/'tests/console/bootstrap.js'), str(ROOT/'tests/console/quality_checks.js'),
            str(ROOT/'apps/resource-console')], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual(receipt['quality_checks'], 8)
        self.assertEqual(receipt['failed'], 0)

    def test_fixed_execution_client_original_handle_and_unknown_outcome(self):
        self.assertEqual(os.environ.get('V4_OUTER_SEATBELT'), '1')
        result = subprocess.run([os.environ['V4_TEST_JS'], '--std',
            str(ROOT/'tests/console/bootstrap.js'), str(ROOT/'tests/console/execution_checks.js'),
            str(ROOT/'apps/resource-console')], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        receipt = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual(receipt['execution_checks'], 8)
        self.assertEqual(receipt['failed'], 0)

    def test_local_assets_csp_and_accessible_unique_elements(self):
        class Page(HTMLParser):
            def __init__(self):
                super().__init__(); self.ids=[]; self.assets=[]; self.policy=None; self.inline_scripts=0
            def handle_starttag(self, tag, values):
                a=dict(values)
                if 'id' in a: self.ids.append(a['id'])
                if tag=='script':
                    if 'src' in a: self.assets.append(a['src'])
                    else: self.inline_scripts+=1
                if tag=='link': self.assets.append(a['href'])
                if tag=='meta' and a.get('http-equiv')=='Content-Security-Policy': self.policy=a['content']
        page=Page(); page.feed((ROOT/'apps/resource-console/index.html').read_text())
        self.assertEqual(len(page.ids),len(set(page.ids)))
        self.assertEqual(page.inline_scripts,0)
        self.assertIn("connect-src 'none'",page.policy)
        self.assertIn("default-src 'none'",page.policy)
        for asset in page.assets:
            self.assertNotIn(':',asset)
            self.assertTrue((ROOT/'apps/resource-console'/asset).is_file())
        for identity in ['snapshot-file','search','status-filter','message','detail']:
            self.assertIn(identity,page.ids)
