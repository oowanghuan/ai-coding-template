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
        self.assertEqual(receipt['console_checks'], 19)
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
