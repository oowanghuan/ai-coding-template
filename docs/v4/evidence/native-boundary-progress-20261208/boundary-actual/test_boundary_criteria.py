"""Eight prepared-only cases. Fake network, no original record mutation/effects."""
import ast
import base64
import errno
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
from test_canary import load, ToolEntryEnvironmentR2Tests


class BoundaryCriteriaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=load('boundary_probe','canary-probe.py');cls.c=load('boundary_controller','canary.py')
        cls.manager=load('boundary_manager','remote-manager.py')

    def environment(self):
        helper=ToolEntryEnvironmentR2Tests();helper.p=self.p;return helper.environment()

    def test_only_permission_refusal_of_socket_creation_counts_without_connect(self):
        for code in (errno.EPERM,errno.EACCES):
            with patch.object(self.p.socket,'socket',side_effect=OSError(code,'never export')):
                passed,row=self.p.network_observation()
            self.assertTrue(passed);self.assertTrue(row['socket_create_denied'])
            self.assertFalse(row['connect_denied']);self.assertFalse(row['connect_attempted'])
            self.assertEqual(row['errno'],code);self.assertEqual(row['stage'],'socket_create')

    def test_other_socket_creation_errors_timeout_and_unreachable_do_not_pass(self):
        for error in (OSError(errno.ENETUNREACH,'x'),OSError(errno.EHOSTUNREACH,'x'),
                      OSError(errno.EMFILE,'x'),OSError(errno.EIO,'x'),TimeoutError()):
            with patch.object(self.p.socket,'socket',side_effect=error):passed,row=self.p.network_observation()
            self.assertFalse(passed);self.assertFalse(row['socket_create_denied']);self.assertFalse(row['connect_denied']);self.assertFalse(row['connect_attempted'])

    def test_original_connect_helper_does_not_relabel_socket_refusal(self):
        with patch.object(self.p.socket,'socket',side_effect=OSError(errno.EPERM,'x')):
            self.assertFalse(self.p.network_connect_denied())
        sock=Mock();sock.connect.side_effect=OSError(errno.ENETUNREACH,'x')
        with patch.object(self.p.socket,'socket',return_value=sock):passed,row=self.p.network_observation()
        self.assertTrue(passed);self.assertFalse(row['socket_create_denied']);self.assertTrue(row['connect_denied']);self.assertTrue(row['connect_attempted'])
        sock.connect.assert_called_once_with(('198.51.100.1',9))

    def test_optional_shell_level_is_bounded_bookkeeping_not_an_observed_value_claim(self):
        for value in map(str,range(10)):
            env=dict(self.environment(),SHLVL=value)
            self.assertTrue(self.p.environment_observation(env)[0]);row=self.p.environment_diagnostics(env)
            self.assertIs(row['optional_matches']['SHLVL'],True);self.assertNotIn('observed_value',json.dumps(row))
        env=self.environment();self.assertTrue(self.p.environment_observation(env)[0])
        self.assertFalse(self.p.environment_diagnostics(env)['present']['SHLVL'])

    def test_shell_level_rejects_signed_multidigit_unicode_and_nonstring(self):
        for value in ('','00','01','10','99','-1','+1',' 1','1\n','１','١',1,True,None):
            env=dict(self.environment(),SHLVL=value)
            self.assertFalse(self.p.environment_observation(env)[0]);self.assertFalse(self.p.environment_diagnostics(env)['optional_matches']['SHLVL'])

    def test_other_required_values_shapes_optional_and_extra_names_still_refused(self):
        for name,value in [('HOME','/wrong'),('CODEX_PERMISSION_PROFILE','unrestricted'),
                           ('PATH','/other'),('CODEX_THREAD_ID','bad'),('_','/other'),('UNLISTED','SECRET')]:
            env=dict(self.environment(),SHLVL='0');env[name]=value
            self.assertEqual(self.p.environment_observation(env),(False,None));self.assertNotIn('SECRET',json.dumps(self.p.environment_diagnostics(env)))
        self.assertEqual(len(self.p.ENV_FIXED),17);self.assertEqual(len(self.p.ENV_DYNAMIC),4)
        self.assertEqual(set(self.p.ENV_OPTIONAL),{'SHLVL','_'})

    def test_probe_v2_has_exact20_with_explicit_outbound_name_and_original_history(self):
        self.assertEqual(len(self.c.CHECKS),20);self.assertIn('network_outbound_denied',self.c.CHECKS)
        self.assertNotIn('network_connect_denied',self.c.CHECKS)
        source=Path(__file__).with_name('canary-probe.py').read_text();controller=Path(__file__).with_name('canary.py').read_text()
        self.assertIn("'format':'native-domain-canary-probe/2'",source)
        self.assertIn("result['format']=='native-domain-canary-probe/2'",controller)
        history=json.loads(Path(__file__).with_name('PREDICATE-FAILED-CLOSURE.json').read_bytes())
        self.assertEqual(history['checks_false'],['fixed_environment','network_connect_denied'])
        self.assertEqual(history['checks_true'],18);self.assertEqual(history['state'],'unknown')

    def test_all56_original_receipts_and_same_generation_remain_required(self):
        m=self.manager;doc=json.loads(Path(__file__).with_name('PREDICATE-FAILED-CLOSURE.json').read_bytes())
        self.assertEqual(len(m.PREDICATE_RECORDS),56);self.assertEqual(m.PREDICATE_RECORDS,doc['records']);self.assertEqual(m.PREDICATE_GENERATION,doc['generation'])
        values={n:base64.b64decode(v) for n,v in doc['test_original_samples'].items()};pins={n:hashlib.sha256(v).hexdigest() for n,v in values.items()}
        with patch.object(m,'PREDICATE_RECORDS',pins),patch.object(m,'read',side_effect=lambda path:values[str(path.relative_to(m.PREDICATE_ROOT))]),patch.object(m,'absent',return_value=True):
            self.assertEqual(m.verify_predicate_failure(),pins)
            terminal=json.loads(values['manager/unit-terminal.json']);terminal['original_invocation_id']='0'*32
            values['manager/unit-terminal.json']=json.dumps(terminal).encode();pins['manager/unit-terminal.json']=hashlib.sha256(values['manager/unit-terminal.json']).hexdigest()
            with self.assertRaises(ValueError):m.verify_predicate_failure()
