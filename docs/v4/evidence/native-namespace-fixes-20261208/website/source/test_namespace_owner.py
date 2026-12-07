"""Prepared only: fixed mapping/kernel-I/O fakes and owned temp files; no namespace/product API.

The observed UID mapping is real historical input. All binary/mount metadata in
these unit cases is explicit fake data, not new OS isolation evidence.
"""
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
MAP=b'      1000          0          1\n'
RO=b'10 1 8:1 /usr/bin/python3.14 /usr/bin/python3.14 ro,relatime - ext4 /dev/root rw\n'


def load(name):
    spec=importlib.util.spec_from_file_location('namespace_owner_'+name.replace('-','_'),HERE/(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


@unittest.skipUnless(os.environ.get('V4_TEST_NATIVE_NAMESPACE_OWNER')=='1','requires exact isolated harness')
class NamespaceOwnerSuccessorTests(unittest.TestCase):
    def setUp(self):
        self.entry=load('website-entry');self.caller=load('initialize-product');self.domain=load('install-product-domain-r2')

    @contextlib.contextmanager
    def kernel(self,module,*,uid=65534,maps=MAP,mount=RO,changed=False,writable=False,bad_hash=False):
        raw=b'explicit synthetic binary bytes\n'
        def metadata(mode,owner,size=0):
            return SimpleNamespace(st_dev=1,st_ino=11,st_uid=owner,st_mode=mode,st_nlink=1,
                st_size=size,st_mtime_ns=1,st_ctime_ns=1)
        binary=metadata(stat.S_IFREG|(0o777 if writable else 0o755),uid,len(raw))
        parent=metadata(stat.S_IFDIR|0o755,0)
        class Parent:
            parents=()
            def lstat(self):return parent
        class Binary:
            parent=Parent()
            def lstat(self):
                value=metadata(binary.st_mode,uid,len(raw));value.st_ino=12 if changed else 11;return value
        opened=[];closed=[];handles={}
        def opened_fd(path,flags):
            key='/usr/bin/python3.14' if isinstance(path,Binary) else path
            self.assertIn(key,('/usr/bin/python3.14','/proc/self/uid_map','/proc/self/gid_map','/proc/self/mountinfo'))
            self.assertTrue(flags&os.O_NOFOLLOW);self.assertTrue(flags&os.O_NONBLOCK)
            fd=10+len(opened);opened.append(key);handles[fd]=key;return fd
        def fstat(fd):return binary if handles[fd]=='/usr/bin/python3.14' else metadata(stat.S_IFREG|0o444,1000)
        def fdopen(fd,mode,closefd):
            self.assertFalse(closefd)
            key=handles[fd]
            return io.BytesIO(raw if key=='/usr/bin/python3.14' else mount if key.endswith('mountinfo') else maps)
        proxy=SimpleNamespace(open=opened_fd,fstat=fstat,fdopen=fdopen,close=closed.append,
            O_RDONLY=os.O_RDONLY,O_NONBLOCK=os.O_NONBLOCK,O_NOFOLLOW=os.O_NOFOLLOW,O_CLOEXEC=os.O_CLOEXEC)
        def literal(path):self.assertEqual(path,'/usr/bin/python3.14');return Binary()
        with patch.object(module,'os',proxy),patch.object(module,'Path',literal),patch.object(module,'PYTHON_SHA',('0'*64 if bad_hash else hashlib.sha256(raw).hexdigest())):
            yield raw,opened,closed
        self.assertEqual(len(opened),len(closed))

    def test_exact_mapping_and_readonly_mount_accept(self):
        self.entry.python_namespace_contract(MAP,MAP,RO)
        self.caller.python_namespace_contract(MAP,MAP,RO)

    def test_mapping_drift_and_extra_mapping_reject(self):
        for raw in (b'0 1000 1\n',b'1000 1000 1\n',MAP+b'0 1 1\n',b'1000 0 2\n'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):self.entry.python_namespace_contract(raw,MAP,RO)

    def test_mount_rw_missing_duplicate_and_parent_only_reject(self):
        for raw in (RO.replace(b' ro,',b' rw,'),RO+RO,RO.replace(b'/usr/bin/python3.14',b'/usr/bin'),b'broken\n'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):self.entry.python_namespace_contract(MAP,MAP,raw)

    def test_pinned_overflow_binary_uses_exact_maps_and_closes(self):
        for module in (self.entry,self.caller):
            with self.kernel(module) as (raw,opened,closed):
                self.assertEqual(module.fixed_python(),raw)
                self.assertEqual(opened,['/usr/bin/python3.14','/proc/self/uid_map','/proc/self/gid_map','/proc/self/mountinfo'])

    def test_original_host_owner_preserves_no_namespace_requirement(self):
        with self.kernel(self.entry,uid=0) as (raw,opened,closed):
            self.assertEqual(self.entry.fixed_python(),raw);self.assertEqual(opened,['/usr/bin/python3.14'])

    def test_bad_binary_hash_writable_identity_and_map_reject(self):
        for kwargs in ({'bad_hash':True},{'writable':True},{'changed':True},{'uid':65533},{'maps':b'1000 1000 1\n'}):
            with self.subTest(kwargs=kwargs),self.kernel(self.entry,**kwargs),self.assertRaises(ValueError):self.entry.fixed_python()

    def test_generic_readers_still_reject_overflow_owner(self):
        for module,name in ((self.entry,'read'),(self.caller,'bounded_entry')):
            # Literal binary test double reaches the ordinary file-owner gate;
            # it does not use the special fixed_python implementation.
            with self.kernel(module),self.assertRaises(ValueError):getattr(module,name)(module.Path('/usr/bin/python3.14'),1024)

    def test_all_three_callers_use_same_fixed_python_guard(self):
        entries={n:ast.parse((HERE/(n+'.py')).read_text()) for n in ('website-entry','initialize-product','materialize-startup')}
        bodies=[]
        for name in ('website-entry','initialize-product'):
            bodies.append([ast.dump(n,include_attributes=False) for n in entries[name].body if isinstance(n,ast.FunctionDef) and n.name in ('fixed_python','python_namespace_contract')])
        self.assertEqual(bodies[0],bodies[1])
        self.assertIn('entry.fixed_python()', (HERE/'materialize-startup.py').read_text())
        self.assertEqual(self.caller.ENTRY_SHA,hashlib.sha256((HERE/'website-entry.py').read_bytes()).hexdigest())
        self.assertEqual(load('materialize-startup').CALLER_SHA,hashlib.sha256((HERE/'initialize-product.py').read_bytes()).hexdigest())

    def test_console_inputs_mount_and_original_transport_slot(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder)
            for name in ('control','project','installation','console-inputs','resource-startup'):(base/name).mkdir()
            with patch.object(self.domain,'BASE',base),patch.object(self.domain,'CONTROL',base/'control'):
                argv=self.domain.command('apply','a'*64,3,4)
                self.assertIn(str(base),argv)
                (base/'unexpected').mkdir()
                with self.assertRaises(ValueError):self.domain.command('apply','a'*64,3,4)
        self.assertEqual(self.domain.phase_slot('prepare'),'prepare-r2')
        self.assertEqual(self.domain.phase_slot('apply'),'apply')
        self.assertEqual(self.domain.PYTHON_SHA,'b8d8288faefdd300201f43fcf00f6f539a27218eeed3a3dff5ab10b9c4c99700')

    def test_exact_four_file_projection_preserves_78_original_entries(self):
        projection=json.loads((HERE/'PRODUCT-PROJECTION.json').read_bytes())
        new=json.loads((HERE/'website-source-pins.json').read_bytes())['sha256']
        self.assertEqual((projection['old_count'],projection['new_count'],projection['unchanged_count']),(81,82,78))
        self.assertEqual(len(new),82)
        original=json.loads((HERE/'website-source-pins.original.json').read_bytes())['sha256']
        self.assertEqual(sum(new.get(name)==pin for name,pin in original.items()),78)
        self.assertEqual(set(new)-set(original),{'framework/quality/expense_checker_single.py'})
        self.assertEqual(len(projection['changes']),4)
        self.assertEqual(sum(row['old_sha256'] is None for row in projection['changes']),1)
        for row in projection['changes']:
            self.assertEqual(hashlib.sha256((HERE/'product'/row['path']).read_bytes()).hexdigest(),row['new_sha256'])
            self.assertEqual(new[row['path']],row['new_sha256'])
        self.assertEqual(self.caller.SOURCE_SHA,hashlib.sha256((HERE/'website-source-pins.json').read_bytes()).hexdigest())
