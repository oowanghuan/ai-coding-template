"""Prepared fixed composition tests; no bwrap/Popen/Git/network or CP314 import.

Original product APIs already have 62/26/7 scoped validations. These tests only
cover new fixed mount/input/gate routing. They are NOT_RUN until exact isolated
harness review. Never discover arbitrary tests or execute this on the host.
"""
import hashlib
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


class InstallDomainContracts(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('fixed_install_domain',Path(__file__).with_name('install-domain.py'))
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name)/'product';base.mkdir(mode=0o700);control=base/'control';control.mkdir(mode=0o700)
        (control/'product').mkdir();(control/'python14').mkdir();(control/'setup.json').write_bytes(b'original')
        self.m.BASE=base;self.m.CONTROL=control
        self.m.ROOT=Path(self.temp.name)/'runtime';self.m.ROOT.mkdir(mode=0o700)
        self.m.LAUNCHER=self.m.ROOT/'install-domain.py'

    def mounts(self,argv,flag):
        return [(argv[i+1],argv[i+2]) for i,x in enumerate(argv) if x==flag]

    def test_abi_has_no_writable_host_bind_no_git_or_arbitrary_command(self):
        a=self.m.command('abi','a'*64,10,11)
        self.assertEqual(self.mounts(a,'--bind'),[])
        self.assertIn((str(self.m.BASE),str(self.m.BASE)),self.mounts(a,'--ro-bind'))
        self.assertNotIn('/usr/bin/git',a)
        self.assertIn('--unshare-net',a);self.assertIn('--as-pid-1',a)
        self.assertEqual(a[-5:],[str(self.m.LAUNCHER),'inside','abi','10','a'*64])

    def test_prepare_only_original_base_writable_control_and_runtime_readonly(self):
        a=self.m.command('prepare','a'*64,10,11)
        self.assertEqual(self.mounts(a,'--bind'),[(str(self.m.BASE),str(self.m.BASE))])
        self.assertIn((str(self.m.CONTROL),str(self.m.CONTROL)),self.mounts(a,'--ro-bind'))
        self.assertIn((str(self.m.ROOT),str(self.m.ROOT)),self.mounts(a,'--ro-bind'))
        self.assertIn(('/usr/bin/git','/usr/bin/git'),self.mounts(a,'--ro-bind'))

    def test_materializer_preserves_every_existing_control_object_readonly(self):
        a=self.m.command('materialize','a'*64,10,11)
        mounts=self.mounts(a,'--ro-bind')
        for p in self.m.CONTROL.iterdir():self.assertIn((str(p),str(p)),mounts)
        self.assertNotIn('/usr/bin/git',a)
        self.assertNotIn((str(self.m.CONTROL),str(self.m.CONTROL)),mounts)

    def test_unexpected_original_base_or_symlink_refuses_before_process(self):
        (self.m.BASE/'credentials').mkdir()
        with self.assertRaises(ValueError):self.m.command('prepare','a'*64,10,11)
        (self.m.BASE/'credentials').rmdir()
        (self.m.CONTROL/'bad').symlink_to('/etc/passwd')
        with self.assertRaises(ValueError):self.m.command('materialize','a'*64,10,11)

    def test_expired_or_stopped_guard_never_renews_deadline(self):
        with patch.object(self.m.time,'monotonic',return_value=10),patch.object(self.m.time,'time',return_value=100):
            with self.assertRaises(ValueError):self.m.guard(9,200)
            with self.assertRaises(ValueError):self.m.guard(11,100)
            self.m.STOP=True
            with self.assertRaises(ValueError):self.m.guard(11,200)

    def test_original_raw_exclusive_write_preserves_unknown_prefix(self):
        p=self.m.ROOT/'prepare-intent.json';self.m.save(p,b'original')
        with self.assertRaises(FileExistsError):self.m.save(p,b'replacement')
        self.assertEqual(self.m.read(p),b'original')

    def test_bad_phase_pin_and_alias_fd_cannot_form_argv(self):
        for phase,pin,a,b in [('arbitrary','a'*64,10,11),('prepare','A'*64,10,11),('prepare','a'*64,10,10),('prepare','a'*64,True,11)]:
            with self.subTest(phase=phase,pin=pin,a=a,b=b),self.assertRaises(ValueError):self.m.command(phase,pin,a,b)

    def test_exact_bwrap_pwd_environment_and_no_extra_or_wrong_values(self):
        value={'PATH':'/usr/bin','HOME':'/tmp','LANG':'C.UTF-8','PWD':'/'}
        self.m.check_environment(value)
        for change in ({'PWD':'/tmp'},{'UNRELATED_SECRET':'never logged'}):
            with self.subTest(change=tuple(change)),self.assertRaises(ValueError):
                self.m.check_environment(dict(value,**change))
        value.pop('PWD')
        with self.assertRaises(ValueError):self.m.check_environment(value)
        with self.assertRaises(ValueError):self.m.stage('arbitrary value')
        self.m.stage('environment');self.assertEqual(self.m.DIAGNOSTIC_STAGE,'environment')
        with patch.object(self.m,'read',return_value=b'changed original'),self.assertRaises(ValueError):self.m.prior_abi()
