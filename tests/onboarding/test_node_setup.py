"""Prepared NOT_RUN. Execute only inside an independently admitted test boundary.

Synthetic fixed-reader/unit fixtures are not native-node or installation proof.
No production credentials, package managers, providers or system writes tested.
"""
import copy
import io
import os
from pathlib import Path
import shlex
import stat
import tempfile
import types
import unittest
from unittest.mock import patch

from framework.local import node_setup as setup
from scripts import v4_worker_setup as cli


def observation():
    present = lambda value: setup._fact('present', value, 'observed')
    item = dict(format=setup.FORMAT, sources=copy.deepcopy(setup.SOURCES),
        facts=dict(system=present('Linux'), architecture=present('x86_64'), distribution=present('ubuntu'),
                   release=present('26.04'), logical_cpus=present(4), memory_bytes=present(7 * 1024 ** 3)),
        packages={key: present('1.2.3-1ubuntu1') for key in setup.PACKAGES},
        tools={tool: {loc: setup._fact('missing', reason='not_found') if tool == 'codex' else
                     setup._fact('present_unverified', dict(kind='regular', size=1024, mode=0o755), 'observed')
                     for loc in locations} for tool, locations in setup.LOCATIONS.items()})
    item['observation_sha256'] = setup._hash(item)
    return item


def reseal(item):
    item['observation_sha256'] = setup._hash({key: value for key, value in item.items() if key != 'observation_sha256'})
    return item


class NodeSetupTests(unittest.TestCase):
    def test_exact_release_plan_is_deterministic_data_and_not_installation(self):
        facts = observation(); before = copy.deepcopy(facts)
        first = setup.plan(facts, version='0.174.0')
        self.assertEqual(first, setup.plan(facts, version='0.174.0'))
        self.assertEqual(facts, before)
        self.assertEqual(first['status'], 'reviewable_proposal')
        self.assertEqual(first['artifact']['sha256'], 'c354d08714521549f1b7f68de00c1eceab1672ef621f421e803ba056a7a51013')
        self.assertFalse(first['installation_authorized']); self.assertFalse(first['effects_implemented'])
        self.assertEqual(first['admin_actions'], [])

    def test_missing_unknown_version_and_latest_do_not_select_release(self):
        facts = observation()
        self.assertIn('exact_cli_version_required', setup.plan(facts)['blockers'])
        self.assertIsNone(setup.plan(facts, version='0.175.0')['artifact'])
        for value in ('latest', '0.174', '0.174.0;id', '$(id)', True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                setup.plan(facts, version=value)

    def test_existing_binary_or_symlink_is_preserved_not_verified_installed(self):
        for kind in ('regular', 'symlink', 'other'):
            facts = observation()
            facts['tools']['codex']['codex-user-local'] = setup._fact('present_unverified', dict(kind=kind, size=24, mode=0o755), 'observed')
            proposed = setup.plan(reseal(facts), version='0.174.0')
            self.assertEqual(proposed['action'], 'preserve_existing')
            self.assertEqual(proposed['readiness']['installed'], 'present_unverified')
            self.assertEqual(proposed['readiness']['authenticated'], 'unknown')
            self.assertEqual(proposed['readiness']['registered'], 'unknown')
            self.assertEqual(proposed['readiness']['execution_admitted'], 'not_checked')
            self.assertFalse(proposed['readiness']['schedulable'])

    def test_unknown_location_is_not_absence(self):
        facts = observation(); facts['tools']['codex']['codex-local'] = setup._fact(reason='access_denied')
        self.assertEqual(setup.plan(reseal(facts), version='0.174.0')['readiness']['installed'], 'unknown')

    def test_missing_dependency_cannot_request_unpinned_package_install(self):
        facts = observation(); facts['packages']['bubblewrap'] = setup._fact('missing', reason='not_found')
        proposed = setup.plan(reseal(facts), version='0.174.0')
        self.assertEqual(proposed['status'], 'blocked')
        self.assertIn('bubblewrap_exact_dependency_source_required', proposed['blockers'])
        self.assertEqual(proposed['dependencies'][2]['action'], 'blocked')

    def test_unsupported_or_unknown_system_and_other_cli_do_not_gain_admission(self):
        facts = observation(); facts['facts']['architecture'] = setup._fact('present', 'aarch64', 'observed')
        self.assertEqual(setup.plan(reseal(facts), version='0.174.0')['status'], 'blocked')
        other = setup.plan(observation(), cli='claude', version='0.174.0')
        self.assertIsNone(other['artifact']); self.assertEqual(other['readiness']['installed'], 'unknown')

    def test_changed_observation_retains_original_operation_when_reconciled(self):
        original = setup.plan(observation(), version='0.174.0')
        changed = observation(); changed['facts']['logical_cpus']['value'] = 8; reseal(changed)
        result = setup.reconcile(original, changed)
        self.assertEqual(result['status'], 'stale_observation')
        self.assertEqual(result['operation_id'], original['operation_id'])
        self.assertFalse(result['replay_authorized'])
        self.assertNotEqual(original['plan_sha256'], setup.plan(changed, version='0.174.0')['plan_sha256'])

    def test_original_unknown_or_committed_receipt_never_replans_or_asserts_effects(self):
        facts = observation(); original = setup.plan(facts, version='0.174.0')
        for state in ('preparing', 'unknown', 'committed', 'rolled_back'):
            receipt = dict(operation_id=original['operation_id'], plan_sha256=original['plan_sha256'], state=state)
            result = setup.reconcile(original, facts, receipt=receipt)
            self.assertEqual(result['status'], 'reconciliation_required')
            self.assertEqual(result['operation_id'], original['operation_id'])
            self.assertFalse(result['effects_implemented'])

    def test_wrong_receipt_or_rehashed_artifact_modification_rejected(self):
        facts = observation(); original = setup.plan(facts, version='0.174.0')
        with self.assertRaises(ValueError):
            setup.reconcile(original, facts, receipt=dict(operation_id='new', plan_sha256=original['plan_sha256'], state='unknown'))
        changed = copy.deepcopy(original); changed['artifact']['url'] = 'https://example.invalid/latest'
        changed['plan_sha256'] = setup._hash({k: v for k, v in changed.items() if k != 'plan_sha256'})
        with self.assertRaises(ValueError): setup.reconcile(changed, facts)

    def test_poisoned_extra_fields_or_fact_types_rejected_even_if_rehashed(self):
        for change in ('extra', 'boolean', 'path'):
            facts = observation()
            if change == 'extra': facts['command'] = 'sh'
            if change == 'boolean': facts['facts']['logical_cpus']['value'] = True
            if change == 'path': facts['facts']['distribution']['value'] = '/secret'
            with self.assertRaises(ValueError): setup.plan(reseal(facts), version='0.174.0')

    def test_fixed_reader_rejects_file_size_before_read_and_never_executes(self):
        info = types.SimpleNamespace(st_mode=stat.S_IFREG, st_size=16385)
        with patch.object(setup.Path, 'is_symlink', return_value=False), patch.object(setup.os, 'open', return_value=9), \
             patch.object(setup.os, 'fstat', return_value=info), patch.object(setup.os, 'close') as close, \
             patch.object(setup.os, 'read', side_effect=AssertionError('must not read oversized file')):
            raw, error = setup._fixed_bytes('release')
        self.assertIsNone(raw); self.assertEqual(error['reason'], 'unsafe_source'); close.assert_called_once_with(9)
        with self.assertRaises(KeyError): setup._fixed_bytes('/arbitrary/path')

    def test_user_symlink_metadata_and_poisoned_program_are_never_executed(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary).resolve(); directory = home / '.local/bin'; directory.mkdir(parents=True)
            (directory / 'codex').symlink_to(home / 'secret-not-opened')
            with patch.object(setup.Path, 'read_bytes', side_effect=AssertionError('no binary reads')):
                result = setup._path_fact('codex-user-local', str(home))
            self.assertEqual(result['value']['kind'], 'symlink')
            (directory / 'codex').unlink()
            (directory / 'codex').write_text('#!/bin/sh\n: > ' + shlex.quote(str(home / 'NEVER_EXECUTE')) + '\n')
            (directory / 'codex').chmod(0o755)
            self.assertEqual(setup._path_fact('codex-user-local', str(home))['state'], 'present_unverified')
            self.assertFalse((home / 'NEVER_EXECUTE').exists())

    def test_fixed_reader_rejects_links_nonregular_and_preserves_read_failure_kinds(self):
        with patch.object(setup.Path, 'is_symlink', return_value=True), \
             patch.object(setup.os, 'open', side_effect=AssertionError('must not follow link')):
            self.assertEqual(setup._fixed_bytes('release')[1]['reason'], 'unsafe_source')
        info = types.SimpleNamespace(st_mode=stat.S_IFIFO, st_size=0)
        with patch.object(setup.Path, 'is_symlink', return_value=False), patch.object(setup.os, 'open', return_value=9), \
             patch.object(setup.os, 'fstat', return_value=info), patch.object(setup.os, 'close'), \
             patch.object(setup.os, 'read', side_effect=AssertionError('must not read device')):
            self.assertEqual(setup._fixed_bytes('release')[1]['reason'], 'unsafe_source')
        for error, state, reason in [(FileNotFoundError(), 'missing', 'not_found'),
                                     (PermissionError(), 'unknown', 'access_denied'),
                                     (OSError('do-not-export'), 'error', 'read_error')]:
            with patch.object(setup.Path, 'is_symlink', return_value=False), patch.object(setup.os, 'open', side_effect=error):
                self.assertEqual(setup._fixed_bytes('release'), (None, setup._fact(state, reason=reason)))

    def test_fixed_reader_changed_source_is_not_a_stable_observation(self):
        before = types.SimpleNamespace(st_mode=stat.S_IFREG, st_size=2, st_dev=1, st_ino=2, st_mtime_ns=1)
        after = types.SimpleNamespace(st_mode=stat.S_IFREG, st_size=2, st_dev=1, st_ino=2, st_mtime_ns=2)
        with patch.object(setup.Path, 'is_symlink', return_value=False), patch.object(setup.os, 'open', return_value=9), \
             patch.object(setup.os, 'fstat', side_effect=[before, after]), patch.object(setup.os, 'close'), \
             patch.object(setup.os, 'read', side_effect=[b'x\n', b'']):
            self.assertEqual(setup._fixed_bytes('release'), (None, setup._fact(reason='source_changed')))

    def test_collect_uses_fixed_sources_and_drops_unselected_system_metadata(self):
        values = {'release': ('ID=ubuntu\nVERSION_ID="26.04"\nSECRET=do-not-copy\n', None),
                  'memory': ('MemTotal:       7000000 kB\n', None),
                  'packages': ('Package: git\nStatus: install ok installed\nVersion: 2.53.0\nDescription: private text\n', None)}
        with patch.object(setup, '_fixed_bytes', side_effect=lambda key: values[key]), \
             patch.object(setup, '_path_fact', return_value=setup._fact('missing', reason='not_found')):
            result = setup.collect()
        text = setup._canonical(result).decode()
        self.assertNotIn('do-not-copy', text); self.assertNotIn('private text', text)
        self.assertEqual(result['packages']['python3']['state'], 'missing')

    def test_malformed_quotes_and_missing_dpkg_status_remain_unknown(self):
        for release in ('VERSION_ID="26.04', 'VERSION_ID=26.04"', 'VERSION_ID=""26.04""'):
            values = {'release': ('ID=ubuntu\n' + release + '\n', None),
                      'memory': ('MemTotal: 7000000 kB\n', None),
                      'packages': ('Package: git\nVersion: 2.53.0\n', None)}
            with patch.object(setup, '_fixed_bytes', side_effect=lambda key: values[key]), \
                 patch.object(setup, '_path_fact', return_value=setup._fact('missing', reason='not_found')):
                result = setup.collect()
            self.assertEqual(result['facts']['release']['state'], 'unknown')
            self.assertEqual(result['packages']['git']['state'], 'unknown')

    def test_missing_package_database_is_not_evidence_of_package_absence(self):
        values = {'release': ('ID=ubuntu\nVERSION_ID="26.04"\n', None),
                  'memory': ('MemTotal: 7000000 kB\n', None),
                  'packages': (None, setup._fact('missing', reason='not_found'))}
        with patch.object(setup, '_fixed_bytes', side_effect=lambda key: values[key]), \
             patch.object(setup, '_path_fact', return_value=setup._fact('missing', reason='not_found')):
            result = setup.collect()
        for name in setup.PACKAGES:
            self.assertEqual(result['packages'][name], setup._fact(reason='source_missing'))

    def test_ambiguous_package_names_preserve_every_mentioned_target_as_unknown(self):
        valid_git = 'Package: git\nStatus: install ok installed\nVersion: 2.53.0\n'
        for names in (('git', 'other'), ('other', 'git'), ('git', 'python3'), ('git', 'git')):
            ambiguous = ''.join('Package: ' + name + '\n' for name in names)
            ambiguous += 'Status: install ok installed\nVersion: 2.53.0\n'
            for database in (ambiguous, ambiguous + '\n' + valid_git, valid_git + '\n' + ambiguous):
                with self.subTest(names=names, database=database):
                    values = {'release': ('ID=ubuntu\nVERSION_ID=26.04\n', None),
                              'memory': ('MemTotal: 7000000 kB\n', None),
                              'packages': (database, None)}
                    with patch.object(setup, '_fixed_bytes', side_effect=lambda key: values[key]), \
                         patch.object(setup, '_path_fact', return_value=setup._fact('missing', reason='not_found')):
                        result = setup.collect()
                    for name in set(names) & set(setup.PACKAGES):
                        self.assertEqual(result['packages'][name], setup._fact(reason='malformed_metadata'))

    def test_valid_database_without_target_retains_missing_semantics(self):
        values = {'release': ('ID=ubuntu\nVERSION_ID=26.04\n', None),
                  'memory': ('MemTotal: 7000000 kB\n', None),
                  'packages': ('Package: unrelated\nStatus: install ok installed\nVersion: 1.0\n', None)}
        with patch.object(setup, '_fixed_bytes', side_effect=lambda key: values[key]), \
             patch.object(setup, '_path_fact', return_value=setup._fact('missing', reason='not_found')):
            result = setup.collect()
        for name in setup.PACKAGES:
            self.assertEqual(result['packages'][name], setup._fact('missing', reason='not_found'))

    def test_nonexecutable_wrong_kind_and_unresolved_symlink_dependency_block(self):
        for kind, mode in [('regular', 0o644), ('other', 0o755), ('symlink', 0o777)]:
            facts = observation()
            facts['tools']['python']['python-system'] = setup._fact('present_unverified', dict(kind=kind, size=24, mode=mode), 'observed')
            result = setup.plan(reseal(facts), version='0.174.0')
            self.assertIn('python3_tool_metadata_requires_reconciliation', result['blockers'])
            self.assertEqual(result['dependencies'][1]['action'], 'blocked')

    def test_cli_collect_and_plan_need_no_input_file_or_json_edit(self):
        with patch.object(cli, 'collect', return_value=observation()), patch('sys.stdout', new_callable=io.StringIO) as output:
            self.assertEqual(cli.main(['plan', '--cli', 'codex', '--version', '0.174.0']), 0)
            self.assertIn('不会安装', output.getvalue())
        with patch.object(cli, 'collect', return_value=observation()), patch('sys.stdout', new_callable=io.StringIO):
            self.assertEqual(cli.main(['plan', '--json']), 2)


if __name__ == '__main__':
    unittest.main()
