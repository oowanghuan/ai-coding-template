"""Prepared pure mock contracts; import only in independently admitted container.
Never execute manager.main/run or gate harness main in this suite.
"""
import copy,importlib.util,json,select,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def module():
    p=Path(__file__).with_name('manager.py')
    spec=importlib.util.spec_from_file_location('fixed_canary_under_test',p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


class CanaryContracts(unittest.TestCase):
    def setUp(self):self.m=module()

    def test_canonical_identity_rejects_boolean_number(self):
        self.assertFalse(self.m.same({'pid':1},{'pid':True}))

    def test_death_window_never_uses_late_parent_poll(self):
        pair={'second':{'parent_return_not_before_ns':9_000_000_000}}
        self.m.death_window(pair,1_000_000_000,1_499_999_999)
        with self.assertRaises(ValueError):self.m.death_window(pair,1_000_000_000,1_500_000_001)

    def test_death_window_rejects_natural_finish(self):
        with self.assertRaises(ValueError):self.m.death_window({'second':{'parent_return_not_before_ns':1_600_000_000}},1_000_000_000,1_200_000_000)

    def test_strict_exit_requires_pidfd_and_path_absence(self):
        row={'pidfd':{'exit_readable':True,'invalid':False},'stat':{'path_absent':True,'original_present':False}}
        self.m.require_dead(row)
        for section,key,value in [('pidfd','exit_readable',False),('pidfd','invalid',True),('stat','path_absent',False),('stat','original_present',True)]:
            changed=copy.deepcopy(row);changed[section][key]=value
            with self.assertRaises(ValueError):self.m.require_dead(changed)

    def test_pidfd_invalid_never_normalizes_to_exit(self):
        poll=SimpleNamespace(register=lambda *a:None,poll=lambda _: [(31,select.POLLNVAL)])
        with patch.object(self.m.select,'poll',return_value=poll):
            row=self.m.pidfd_events(31)
        self.assertTrue(row['invalid']);self.assertFalse(row['exit_readable'])

    def test_process_identity_closes_pidfd_on_start_drift(self):
        with patch.object(self.m,'proc_start',side_effect=[10,11]),patch.object(self.m.os,'stat',return_value=SimpleNamespace(st_dev=2,st_ino=3)),patch.object(self.m.os,'pidfd_open',return_value=31),patch.object(self.m.os,'close') as close:
            with self.assertRaises(ValueError):self.m.process_identity(20)
            close.assert_called_once_with(31)

    def test_fixed_slot_rejects_arbitrary_root(self):
        for slot in ['../positive','/tmp/owned','parent-death-again',True]:
            with self.assertRaises(ValueError):self.m.fixed_slot(slot)

    def receipt(self):
        m=self.m;root=Path('/fixture/original-case');raw={n:b'original-'+n.encode() for n in m.GUARD_FILES[:4]}
        result=dict(format='expense-guardian-result/1',intent_sha256=m.sha(raw['guardian-intent.json']),ready_sha256=m.sha(raw['guardian-ready.json']),
            reason='parent_exit',signal_attempted=True,signal_returned=True,signal_started_monotonic_ns=1_020_000_000,
            init_pidfd_exit_observed=True,failure=None,exit_code=2,finished_monotonic_ns=1_050_000_000)
        raw['guardian-result.json']=m.canonical(result)
        case=dict(root=str(root),raw_sha256={n:m.sha(raw[n]) for n in m.GUARD_FILES[:4]},intent={'deadline_monotonic_ns':9_000_000_000})
        return raw,result,case

    def call_receipt(self,raw,case,observed=1_100_000_000):
        self.m.ROOT=Path('/fixture')
        with patch.object(self.m,'read',side_effect=lambda p,*_:raw[p.name]),patch.object(Path,'exists',return_value=False):
            return self.m.parent_death_receipt(case,1_000_000_000,observed,{})

    def test_parent_exit_is_emergency_not_normal_domain(self):
        raw,result,case=self.receipt();value=self.call_receipt(raw,case)
        self.assertFalse(value['normal_domain_complete']);self.assertEqual(value['emergency_reason'],'parent_exit')

    def test_parent_receipt_rejects_deadline_and_false_signal(self):
        raw,result,case=self.receipt()
        for key,value in [('reason','deadline'),('signal_returned',False),('signal_attempted',False),('init_pidfd_exit_observed',False),('exit_code',True)]:
            changed=copy.deepcopy(result);changed[key]=value;raw['guardian-result.json']=self.m.canonical(changed)
            with self.assertRaises(ValueError):self.call_receipt(raw,case)

    def test_parent_receipt_rejects_rehashed_original_replacement(self):
        raw,result,case=self.receipt();raw['guardian-ready.json']=b'new'
        result['ready_sha256']=self.m.sha(raw['guardian-ready.json']);raw['guardian-result.json']=self.m.canonical(result)
        with self.assertRaises(ValueError):self.call_receipt(raw,case)

    def test_parent_receipt_rejects_missing_and_extra_record_fields(self):
        raw,result,case=self.receipt()
        for changed in [dict(result,extra=True),{k:v for k,v in result.items() if k!='signal_returned'}]:
            raw['guardian-result.json']=self.m.canonical(changed)
            with self.assertRaises(ValueError):self.call_receipt(raw,case)

    def test_parent_receipt_rejects_late_observation(self):
        raw,result,case=self.receipt()
        with self.assertRaises(ValueError):self.call_receipt(raw,case,1_600_000_000)

    def fd_fixture(self,extra=False,badpid=False):
        m=self.m;parent={'pid':20,'start_ticks':10};child={'pid':30,'start_ticks':11};guardian={'pid':40,'start_ticks':12}
        root=Path('/fixture/original-case');names=['4','5','6']+(['7'] if extra else [])
        def links(p):return str(root) if p.name=='6' else 'anon_inode:[pidfd]'
        def info(p,*_):return ('Pid:\t'+('99' if badpid else ('20' if p.name=='4' else '30'))+'\n').encode()
        return parent,child,guardian,root,names,links,info

    def test_guardian_exact_three_fd_table(self):
        m=self.m;parent,child,g,root,names,links,info=self.fd_fixture()
        with patch.object(m,'proc_start',return_value=12),patch.object(m,'directory',return_value=(1,2)),patch.object(Path,'iterdir',return_value=[Path(n) for n in names]),patch.object(m.os,'readlink',side_effect=links),patch.object(m,'proc_bytes',side_effect=info),patch.object(Path,'stat',return_value=SimpleNamespace(st_mode=0o40700,st_dev=1,st_ino=2)):
            value=m.observe_guardian_fds(g,parent,child,root)
        self.assertEqual(len(value['entries']),3)

    def test_guardian_extra_fd_or_wrong_pidfd_rejected(self):
        for extra,badpid in [(True,False),(False,True)]:
            m=self.m;parent,child,g,root,names,links,info=self.fd_fixture(extra,badpid)
            with patch.object(m,'proc_start',return_value=12),patch.object(m,'directory',return_value=(1,2)),patch.object(Path,'iterdir',return_value=[Path(n) for n in names]),patch.object(m.os,'readlink',side_effect=links),patch.object(m,'proc_bytes',side_effect=info),patch.object(Path,'stat',return_value=SimpleNamespace(st_mode=0o40700,st_dev=1,st_ino=2)):
                with self.assertRaises(ValueError):m.observe_guardian_fds(g,parent,child,root)
