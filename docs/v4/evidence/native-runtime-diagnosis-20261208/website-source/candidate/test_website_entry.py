"""Prepared NOT_RUN: fixed gate/projection contracts, owned files and fakes only.
No product import, listener, systemd, checker, provider, grant or active startup.
"""
import hashlib
import importlib.util
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

@unittest.skipUnless(os.environ.get('V4_OUTER_SEATBELT')=='1','requires reviewed isolated fixture')
class WebsiteEntryContracts(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('fixed_website_entry',Path(__file__).with_name('website-entry.py'))
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name).resolve()

    def gate(self,raw,clock=0):
        m=self.m
        proxy=SimpleNamespace(fstat=lambda _:SimpleNamespace(st_mode=stat.S_IFIFO),read=Mock(return_value=raw))
        writes=Mock()
        with patch.object(m,'os',proxy),patch.object(m,'time',SimpleNamespace(monotonic=lambda:clock)),\
                patch.object(m,'select',SimpleNamespace(select=lambda *_:([0],[],[]))),patch.object(m,'save',writes):
            result=m.gate('a'*64,'b'*64,30)
        return result,writes,proxy.read

    def payload(self):
        return dict(format='native-website-recovery-binding/1',startup_sha256='a'*64,
            service_records_sha256='b'*64,recovery_review_sha256='c'*64)

    def test_original_external_gate_records_only_same_layout_review_pin(self):
        value=self.payload();result,saved,read=self.gate(self.m.canonical(value)+b'\n')
        self.assertEqual(result,value);saved.assert_called_once_with('recovery-gate.json',value)
        read.assert_called_once();self.assertNotIn('capability',result)

    def test_gate_expired_before_read_cannot_renew_or_persist(self):
        m=self.m;reader=Mock();saved=Mock()
        with patch.object(m,'os',SimpleNamespace(fstat=lambda _:SimpleNamespace(st_mode=stat.S_IFIFO),read=reader)),\
                patch.object(m,'time',SimpleNamespace(monotonic=lambda:31)),patch.object(m,'save',saved),self.assertRaises(ValueError):
            m.gate('a'*64,'b'*64,30)
        reader.assert_not_called();saved.assert_not_called()

    def test_gate_refuses_other_generation_extra_fields_and_multiple_frames(self):
        for value in (dict(self.payload(),service_records_sha256='d'*64),dict(self.payload(),approved=True)):
            with self.subTest(value=value),self.assertRaises(ValueError):self.gate(self.m.canonical(value)+b'\n')
        with self.assertRaises(ValueError):self.gate(self.m.canonical(self.payload())+b'\n{}\n')

    def projection(self,files,extra=None):
        m=self.m;root=self.root/'payload';root.mkdir();control=self.root/'control';control.mkdir()
        for name,raw in files.items():
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        value=dict(format='native-website-payload/1',sha256={k:hashlib.sha256(v).hexdigest() for k,v in files.items()})
        raw=m.canonical(value);(control/'pins.json').write_bytes(raw)
        if extra:extra(root)
        # Explicit ordinary fixture read: does not assert production uid/ownership
        # checks passed in this container (production requires UID1000).
        with patch.object(m,'CONTROL',control),patch.object(m,'DEPS',root),\
                patch.object(m,'read',side_effect=lambda p,*_:Path(p).read_bytes()):
            return m.frozen_tree(root,m.sha(raw),'pins.json',('rpds','attrs'))

    def test_exact_projection_reads_original_bytes_without_package_import(self):
        raw=self.projection({'attrs/__init__.py':b'raise RuntimeError("must not import")\n'})
        self.assertEqual(self.m.parse(raw)['sha256']['attrs/__init__.py'],hashlib.sha256(b'raise RuntimeError("must not import")\n').hexdigest())

    def test_projection_refuses_wrong_python_abi_even_when_its_bytes_are_pinned(self):
        with self.assertRaises(ValueError):self.projection({'rpds/rpds.cpython-312-x86_64-linux-gnu.so':b'not executed'})

    def test_projection_refuses_extra_symlink_directory(self):
        elsewhere=self.root/'elsewhere';elsewhere.mkdir()
        with self.assertRaises(ValueError):
            self.projection({'attrs/__init__.py':b''},lambda root:(root/'extra').symlink_to(elsewhere,target_is_directory=True))

    def test_projection_refuses_traversal_without_reading_external_bytes(self):
        m=self.m;raw=m.canonical(dict(format='native-website-payload/1',sha256={'attrs/../../outside':'a'*64}))
        reader=Mock(return_value=raw)
        with patch.object(m,'read',reader),self.assertRaises(ValueError):m.frozen_tree(self.root,m.sha(raw),'pins.json',('attrs',))
        reader.assert_called_once()

    def test_pending_manifest_is_not_activation(self):
        m=self.m;raw=m.canonical(dict(format='native-website-startup/1',entry_sha256=None))
        fake_os=SimpleNamespace(getuid=lambda:1000,fstat=lambda _:SimpleNamespace(st_mode=stat.S_IFIFO),
            O_ACCMODE=os.O_ACCMODE,O_WRONLY=os.O_WRONLY,set_inheritable=Mock())
        with patch.object(m,'os',fake_os),patch.object(m,'fcntl',SimpleNamespace(fcntl=lambda *_:os.O_WRONLY,F_GETFL=0)),\
                patch.object(m,'sys',SimpleNamespace(platform='linux',version_info=(3,14),flags=SimpleNamespace(isolated=1,dont_write_bytecode=1,no_site=1))),\
                patch.object(m,'PYTHON_SHA',m.sha(b'synthetic python bytes')),\
                patch.object(m,'read',side_effect=lambda p,*_:b'synthetic python bytes' if str(p)=='/usr/bin/python3.14' else raw),\
                patch.object(m,'save') as saved,self.assertRaises(ValueError):
            m.main(m.sha(raw))
        saved.assert_not_called()
