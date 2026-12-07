"""Prepared, NOT_RUN. Synthetic bytes/fake Docker only, no daemon effects.

The finalizer regression compiles the exact finally suite from runner.main;
it tests real cleanup callsites with fake dependencies, not full main/runtime.
Run only in an independently reviewed isolated validation package.
"""
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
CID = '1' * 64
SEED = '2' * 64
IMAGE = 'sha256:' + '3' * 64


def load(name):
    spec = importlib.util.spec_from_file_location('absence_' + name.replace('-', '_'), ROOT / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def absent(identity, current=True, image=False):
    prefix = ('Error response from daemon: No such image: ' if current else 'Error: No such image: ') if image else (
        'error: no such object: ' if current else 'Error: No such object: ')
    return 1, b'[]\n', (prefix + identity + '\n').encode()


@unittest.skipUnless(os.environ.get('V4_TEST_DOCKER_ABSENCE') == '1', 'requires reviewed isolated package; selector is not admission')
class AbsenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.control, cls.runner = load('control'), load('postprocess-runner')

    def predicates(self, image=False):
        return [getattr(module, 'image_absent' if image else 'container_absent') for module in (self.control, self.runner)]

    def test_current_and_legacy_container(self):
        for fn in self.predicates():
            for current in (False, True):
                self.assertTrue(fn(*absent(CID, current), CID))

    def test_current_and_legacy_image(self):
        for fn in self.predicates(True):
            for current in (False, True):
                self.assertTrue(fn(*absent(IMAGE, current, True), IMAGE))

    def test_exit_code_is_exact_integer_one(self):
        for image, identity in ((False, CID), (True, IMAGE)):
            _, out, err = absent(identity, image=image)
            for fn in self.predicates(image):
                for code in (True, False, 1.0, '1', None, 0, 2, -1):
                    with self.subTest(image=image, code=code):
                        self.assertFalse(fn(code, out, err, identity))

    def test_stdout_exact_bytes(self):
        for image, identity in ((False, CID), (True, IMAGE)):
            code, _, err = absent(identity, image=image)
            for fn in self.predicates(image):
                for out in (b'[]', b'[]\r\n', b' []\n', b'[]\nextra', b'', '[]\n', bytearray(b'[]\n')):
                    self.assertFalse(fn(code, out, err, identity))

    def test_stderr_no_normalization_or_substrings(self):
        for image, identity in ((False, CID), (True, IMAGE)):
            code, out, err = absent(identity, image=image)
            for fn in self.predicates(image):
                for bad in (err[:-1], err + b'\n', b'warning\n' + err, err + b'extra', err.replace(b'\n', b'\r\n'),
                            err.decode(), bytearray(err), b'', b'permission denied\n'):
                    self.assertFalse(fn(code, out, bad, identity))

    def test_original_identity_and_shape(self):
        for image, identity in ((False, CID), (True, IMAGE)):
            for fn in self.predicates(image):
                self.assertFalse(fn(*absent(identity, image=image), IMAGE if not image else CID))
                self.assertFalse(fn(*absent(identity, image=image), ('sha256:' if image else '') + '4' * 64))
                for bad in ('short', identity + '\n', identity[:-1], 'A' * 64, None, 3):
                    # Even an error echoing a malformed identity cannot establish absence.
                    self.assertFalse(fn(*absent(str(bad), image=image), bad))

    def test_unobserved_case_variant_rejected(self):
        for fn in self.predicates():
            self.assertFalse(fn(1, b'[]\n', ('Error: no such object: ' + CID + '\n').encode(), CID))
        for fn in self.predicates(True):
            self.assertFalse(fn(1, b'[]\n', ('error response from daemon: No such image: ' + IMAGE + '\n').encode(), IMAGE))

    def retirement(self, current=True, corrupt=None):
        module = self.control
        op = dict(state='complete', pending_effect=None, operation_id='run:image', run_id='run', case_id='case',
                  image_sha256='3' * 64, seed_id=SEED, nonce='nonce', image_payload_sha256='payload', registration_sha256='a' * 64)
        manifest = dict(image_sha256=op['image_sha256'], records={'operation.json': 'op-pin', 'derived-image.json': 'image-pin'})
        image = dict(Id=IMAGE, Config={'Labels': {'retained': 'original'}}, RootFS={'Layers': ['fixed']})
        seed = dict(Id=SEED, Image=module.BASE_IMAGE,
                    Config={'Labels': {'v4.operation': 'run:image', 'v4.nonce': 'nonce', 'v4.payload': 'payload'}},
                    Name='/v4-linux-document-input-' + 'a' * 24,
                    State=dict(Status='created', Running=False, Pid=0, StartedAt='0001-01-01T00:00:00Z'))
        files = {'manifest.json': manifest, 'operation.json': op, 'derived-image.json': [image],
                 'record-operation.json': dict(cid=CID, nonce='case-nonce')}
        calls = []
        def raw(path, *args): return json.dumps(files[Path(path).name]).encode()
        def docker(journal, argv, allowed=(0,)):
            calls.append(argv)
            if argv == ['inspect', CID]:
                value = absent(CID, current)
            elif argv == ['inspect', SEED]:
                value = absent(SEED, current) if ['rm', SEED] in calls else (0, json.dumps([seed]).encode(), b'')
            elif argv == ['image', 'inspect', IMAGE]:
                value = absent(IMAGE, current, True) if ['image', 'rm', IMAGE] in calls else (0, json.dumps([image]).encode(), b'')
            elif argv in (['rm', SEED], ['image', 'rm', IMAGE]): value = (0, b'removed\n', b'')
            else: raise AssertionError('unexpected fake Docker command: ' + repr(argv))
            return corrupt(argv, value) if corrupt else value
        with patch.object(module, 'readpin', raw), patch.object(module, 'regular', raw), patch.object(module, 'docker', docker):
            result = module.retire(dict(run_id='run', case_id='case', phases={'record': {}}), 'manifest-pin')
        return result, calls

    def test_retire_current_all_three_absence_calls(self):
        result, calls = self.retirement()
        self.assertEqual(result, dict(seed_removed=SEED, image_removed=IMAGE, original_record_reclassified=False))
        self.assertIn(['inspect', CID], calls)
        self.assertIn(['rm', SEED], calls)
        self.assertIn(['image', 'rm', IMAGE], calls)

    def test_retire_legacy_preserved(self):
        self.assertEqual(self.retirement(False)[0]['image_removed'], IMAGE)

    def test_retire_each_wrong_identity_refused(self):
        for target in (['inspect', CID], ['inspect', SEED], ['image', 'inspect', IMAGE]):
            def corrupt(argv, value):
                if argv == target and value[0] == 1:
                    return value[0], value[1], value[2].replace(argv[-1].encode(), b'wrong-id')
                return value
            with self.subTest(target=target), self.assertRaises(ValueError): self.retirement(corrupt=corrupt)

    def test_retire_each_boolean_exit_refused(self):
        for target in (['inspect', CID], ['inspect', SEED], ['image', 'inspect', IMAGE]):
            def corrupt(argv, value):
                return (True, value[1], value[2]) if argv == target and value[0] == 1 else value
            with self.subTest(target=target), self.assertRaises(ValueError): self.retirement(corrupt=corrupt)

    def cleanup(self, current=True, corrupt=None):
        # Execute the exact original finally suite only, with owned temp log files.
        tree = ast.parse((ROOT / 'postprocess-runner.py').read_text())
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
        finalizers = [n.finalbody for n in main.body if isinstance(n, ast.Try) and n.finalbody
                      and any(isinstance(x, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'cleaning' for t in x.targets) for x in n.finalbody)]
        self.assertEqual(len(finalizers), 1)
        compiled = compile(ast.fix_missing_locations(ast.Module(body=copy.deepcopy(finalizers[0]), type_ignores=[])), '<exact-runner-finalizer>', 'exec')
        journal = dict(seed_create_intent=True, test_create_intent=True, steps=[])
        calls = []
        with tempfile.TemporaryDirectory() as temporary:
            run = Path(temporary)
            def call(argv, **kwargs):
                calls.append(argv)
                value = absent(argv[-1], current, argv[:2] == ['image', 'inspect']) if argv[0] == 'inspect' or argv[:2] == ['image', 'inspect'] else (0, b'removed\n', b'')
                if corrupt: value = corrupt(argv, value)
                index = len(journal['steps']);journal['steps'].append({'index': index})
                (run / ('%02d.stderr.log' % index)).write_bytes(value[2])
                return value[0], value[1]
            def inspect(identity, image=False):
                return dict(Id=identity, State=dict(Running=False, Restarting=False))
            ns = dict(self.runner.__dict__)
            ns.update(cid=CID, seed=SEED, derived=IMAGE, name='helper', seed_name='seed', nonce='fixed',
                      normal_deadline=1000, time=types.SimpleNamespace(monotonic=lambda: 1), journal=journal, run=run,
                      call=call, inspect=inspect, owned=lambda value, is_seed: True, derived_ok=lambda value: True,
                      save=lambda: None, now=lambda: 'fixed')
            exec(compiled, ns)
        return journal, calls

    def test_cleanup_current_helper_seed_and_image(self):
        journal, calls = self.cleanup()
        self.assertTrue(journal['cleanup_confirmed'])
        self.assertTrue(journal['stopped_observed'])
        self.assertIn(['image', 'rm', IMAGE], calls)

    def test_cleanup_legacy_preserved(self):
        self.assertTrue(self.cleanup(False)[0]['cleanup_confirmed'])

    def test_cleanup_wrong_container_retains_image(self):
        def corrupt(argv, value):
            return (1, b'[]\n', b'permission denied\n') if argv == ['inspect', CID] else value
        journal, calls = self.cleanup(corrupt=corrupt)
        self.assertFalse(journal['cleanup_confirmed'])
        self.assertNotIn(['image', 'rm', IMAGE], calls)

    def test_cleanup_image_substring_decoy_rejected(self):
        def corrupt(argv, value):
            return (1, b'[]\n', b'warning\n' + value[2]) if argv == ['image', 'inspect', IMAGE] else value
        journal, _ = self.cleanup(corrupt=corrupt)
        self.assertFalse(journal['cleanup_confirmed'])
        self.assertFalse(journal['cleanup']['derived_image']['removed'])

    def test_cleanup_boolean_absence_is_unknown(self):
        def corrupt(argv, value): return (True, value[1], value[2]) if value[0] == 1 else value
        journal, calls = self.cleanup(corrupt=corrupt)
        self.assertFalse(journal['cleanup_confirmed'])
        self.assertNotIn(['image', 'rm', IMAGE], calls)


if __name__ == '__main__': unittest.main()
