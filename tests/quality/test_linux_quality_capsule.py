"""Prepared NOT_RUN; execute only in an independently reviewed isolated fixture.

Builder cases create owned temporary Git capsules. Checker-unit cases execute
only its fixed source with mocked effects, not a real isolation probe. Neither
the selector nor a passing fake errno check is runtime/collector admission.
"""
import copy
import errno
import hashlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from framework.lite.linux_quality_capsule import (
    CHECKER_SHA256, FORMAT, LINUX_CHECKER, PROFILE,
    make_linux_document_subject, validate_linux_document_subject)
from framework.lite.quality_handoff import prepare_quality_plan
from scripts.run_worker_demo import QUALITY_CHECKER, canonical, make_quality_subject

DATA = b'An independently checkable synthetic document.\n'


def captured(data=DATA):
    binding = dict(format='worker-delivery-binding/1', wp_id='WP-DOC-linux-quality', wp_revision=4,
        assignment_id='assignment-synthetic', worker_id='synthetic-document-worker',
        workspace_id='workspace-synthetic', epoch=1, token=1, path='docs/welcome.md',
        artifact_sha256=hashlib.sha256(data).hexdigest(), baseline_sha='a' * 40,
        authority_sha256='b' * 64, submit_operation_id='original-submit', submit_revision=7,
        provenance='synthetic_fixture', scope='document-artifact')
    return dict(delivery_bytes=data, binding=binding, authority_sha256='b' * 64)


@unittest.skipUnless(os.environ.get('V4_TEST_LINUX_DOCUMENT_CAPSULE') == '1',
                     'prepared only; requires separately admitted exact domain')
class LinuxDocumentCapsuleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.trusted = self.root / 'trusted'; self.trusted.mkdir()
        self.git_root = self.root / 'git'
        self.original = captured()

    def build(self):
        return make_linux_document_subject(self.trusted, self.git_root, self.original)

    def test_real_git_nested_capsule_preserves_original_bytes_and_explicit_profile(self):
        before = copy.deepcopy(self.original); value = self.build()
        self.assertEqual(self.original, before)
        self.assertEqual(set(value), {'format', 'profile', 'capsule'})
        self.assertEqual((value['format'], value['profile']), (FORMAT, PROFILE))
        capsule = value['capsule']; self.assertEqual(set(capsule), {'subject','manifest','commit_object','entrypoint'})
        self.assertEqual(set(capsule['manifest']), {'artifact.txt','check.py','delivery-binding.json'})
        self.assertEqual((self.trusted / 'subject/artifact.txt').read_bytes(), DATA)
        self.assertEqual((self.trusted / 'subject/delivery-binding.json').read_bytes(), canonical(before['binding']))
        self.assertEqual(capsule['manifest']['check.py']['sha256'], CHECKER_SHA256)
        self.assertEqual(validate_linux_document_subject(self.trusted, value), value)
        self.assertNotEqual(capsule['subject']['commit'], before['binding']['baseline_sha'])
        self.assertFalse((self.trusted / 'plan.json').exists())
        self.assertFalse((self.trusted / 'evidence.json').exists())

    def test_original_darwin_api_and_checker_are_unchanged(self):
        self.assertEqual(hashlib.sha256(QUALITY_CHECKER.encode()).hexdigest(),
            '31fe5496ec802a3028197f41574455172b354f142f85da099bba0d273d0cb4c0')
        legacy = self.root / 'darwin'; legacy.mkdir()
        value = make_quality_subject(legacy, self.root / 'darwin-git', self.original)
        self.assertEqual(set(value), {'subject','manifest','commit_object','entrypoint'})
        self.assertEqual((legacy / 'subject/check.py').read_bytes(), QUALITY_CHECKER.encode())
        self.assertNotEqual(hashlib.sha256(QUALITY_CHECKER.encode()).hexdigest(), CHECKER_SHA256)

    def test_linux_wrapper_is_rejected_by_original_darwin_plan_entry(self):
        value = self.build()
        pins = dict(binding_sha256='c'*64, capsule_sha256=hashlib.sha256(canonical(value)).hexdigest(),
                    oracle_sha256='d'*64, collector_sha256='e'*64)
        with self.assertRaises(ValueError):
            prepare_quality_plan(trusted_root=str(self.trusted),scratch_root=str(self.root),
                run_id='original-run',capsule=value,oracle={},reviewed=pins,python_version='unobserved')
        self.assertFalse((self.trusted / 'plan.json').exists())

    def test_wrong_profile_unknown_fields_and_git_identity_refused(self):
        value = self.build()
        for key, altered in [('format','quality-plan/1'), ('profile','macos-seatbelt'), ('extra','unreviewed')]:
            bad = copy.deepcopy(value); bad[key] = altered
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_linux_document_subject(self.trusted, bad)
        bad = copy.deepcopy(value); bad['capsule']['subject']['commit'] = '0' * 40
        with self.assertRaises(ValueError): validate_linux_document_subject(self.trusted, bad)

    def test_mismatched_capture_refused_before_files_or_git(self):
        variants = []
        bad = captured(); bad['delivery_bytes'] = b'changed'; variants.append(bad)
        bad = captured(); bad['authority_sha256'] = 'c' * 64; variants.append(bad)
        bad = captured(); bad['binding']['wp_revision'] = True; variants.append(bad)
        bad = captured(); bad['binding']['path'] = '../escape'; variants.append(bad)
        bad = captured(); bad['binding']['scope'] = 'code-execution'; variants.append(bad)
        for item in variants:
            with self.subTest(item=item['binding']['scope']), self.assertRaises(ValueError):
                make_linux_document_subject(self.trusted, self.git_root, item)
            self.assertEqual(list(self.trusted.iterdir()), []); self.assertFalse(self.git_root.exists())

    def test_existing_or_linked_roots_are_not_overwritten(self):
        alias = self.root / 'linked'; alias.symlink_to(self.trusted, target_is_directory=True)
        with self.assertRaises(ValueError): make_linux_document_subject(alias, self.git_root, self.original)
        self.git_root.mkdir(); (self.git_root / 'keep').write_bytes(b'original')
        with self.assertRaises(ValueError): self.build()
        self.assertEqual((self.git_root / 'keep').read_bytes(), b'original')
        self.assertEqual(list(self.trusted.iterdir()), [])

    def test_changed_checker_artifact_and_extra_files_fail_validation(self):
        value = self.build(); source = self.trusted / 'subject'
        for name, changed in [('check.py', b'print("not the checker")'), ('artifact.txt', b'wrong output')]:
            path = source / name; original = path.read_bytes(); path.chmod(0o600); path.write_bytes(changed)
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_linux_document_subject(self.trusted, value)
            path.write_bytes(original); path.chmod(0o400)
        (source / 'extra').write_bytes(b'not registered')
        with self.assertRaises(ValueError): validate_linux_document_subject(self.trusted, value)

    def test_linked_artifact_and_failed_git_leave_preserved_nonretryable_construction(self):
        with patch('framework.lite.linux_quality_capsule.subprocess.run', side_effect=TimeoutError('owned Git fault')):
            with self.assertRaises(TimeoutError): self.build()
        self.assertTrue((self.trusted / 'subject/artifact.txt').is_file())
        with self.assertRaises(ValueError): self.build()
        other = self.root / 'second'; other.mkdir()
        value = make_linux_document_subject(other, self.root / 'second-git', self.original)
        os.link(other / 'subject/artifact.txt', self.root / 'hardlink')
        with self.assertRaises(ValueError): validate_linux_document_subject(other, value)


@unittest.skipUnless(os.environ.get('V4_TEST_LINUX_DOCUMENT_CAPSULE') == '1',
                     'mocked checker unit cases only; requires separately admitted domain')
class LinuxDocumentCheckerUnitTests(unittest.TestCase):
    def setUp(self):
        # Future isolated test execution only, never a host-side source import.
        self.scope = {'__name__':'fixed_checker_unit', '__file__':'/owned/subject/check.py'}
        exec(compile(LINUX_CHECKER, '<fixed-linux-checker>', 'exec'), self.scope)

    def test_effect_specific_expected_errno_is_a_denial_observation_only(self):
        for name, allowed in self.scope['DENIALS'].items():
            for number in allowed:
                def denied(number=number): raise OSError(number, 'synthetic expected denial')
                self.assertEqual(self.scope['denied'](denied, allowed), (True, number))
        self.assertEqual(self.scope['PROFILE'], PROFILE)

    def test_refused_connection_timeout_missing_path_and_wrong_errors_never_pass(self):
        for number in (errno.ECONNREFUSED, errno.ETIMEDOUT, errno.ENOENT, errno.EEXIST):
            def failure(number=number): raise OSError(number, 'synthetic wrong effect')
            self.assertEqual(self.scope['denied'](failure, self.scope['DENIALS']['network_connect']), (False, number))
        self.assertEqual(self.scope['denied'](lambda: None, self.scope['DENIALS']['case_root_unlink']), (False, None))
        def unrelated(): raise RuntimeError('not a denial')
        self.assertEqual(self.scope['denied'](unrelated, self.scope['DENIALS']['trusted_plan_write_open']), (False, None))

    def test_wrong_platform_root_or_credential_presence_fail_before_any_effect(self):
        for platform, uid, environment in [('darwin',65534,{}),('linux',0,{}),('linux',65534,{'GH_TOKEN':'SYNTHETIC_MARKER'})]:
            error = io.StringIO()
            with patch.object(self.scope['sys'],'platform',platform), patch.object(self.scope['os'],'geteuid',return_value=uid),\
                    patch.dict(self.scope['os'].environ,environment,clear=True), patch.object(self.scope['sys'],'stderr',error),\
                    patch.object(self.scope['os'],'rmdir') as unlink, patch.object(self.scope['socket'],'socket') as connect:
                self.assertEqual(self.scope['main'](), 3)
                unlink.assert_not_called(); connect.assert_not_called()
            self.assertNotIn('SYNTHETIC_MARKER', error.getvalue())
            self.assertIn('"execution_admitted": false', error.getvalue())
