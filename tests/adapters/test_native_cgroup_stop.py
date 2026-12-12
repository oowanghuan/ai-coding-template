"""Prepared mock stop integration; no actual CLI, fork, cgroup or signals.

Original ProcessExecutor defaults and every changed termination call site are
covered separately. Source preparation only; not kernel stop/admission proof.
"""
from contextlib import nullcontext
import copy
from pathlib import Path
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from framework.adapters import invocation as inv
from framework.adapters import native_cgroup as domain
from framework.adapters.runspec import bounded_run_request
from framework.lite.native_task import PROMPT


class NativeStopIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.proc = Mock(returncode=None)
        self.proc.poll.return_value = None
        self.proc.stdout.fileno.return_value = 3
        self.proc.stderr.fileno.return_value = 4
        self.scope = Mock()
        def stopped(record, proc):
            proc.returncode = 0
            proc.poll.return_value = 0
            return {'state':'domain_observed','writer_stop_confirmed':False}
        self.scope.stop.side_effect = stopped
        self.record = dict(invocation_id='inv-'+'a'*64, state='running', exit_code=None,
            binding_sha256='b'*64, intent_sha256='c'*64, stdout_sha256=None, stderr_sha256=None)

    def supervisor(self):
        executor = inv.ProcessExecutor.__new__(inv.ProcessExecutor)
        executor.root = self.root
        executor.native_scope = self.scope
        executor.runtime_guard = None
        executor._mutex = threading.RLock()
        executor._live = {self.record['invocation_id']: {} }
        executor._lock = lambda: nullcontext()
        live = dict(process=self.proc, stop=threading.Event())
        selector = Mock()
        selector.get_map.return_value = {1: True}
        selector.select.return_value = []
        return executor, live, selector

    def run_supervisor(self, executor, live, selector, *, seconds=10, limit=1024, times=None, read=b''):
        with patch.object(inv.selectors, 'DefaultSelector', return_value=selector), \
                patch.object(inv.os, 'set_blocking'), patch.object(inv.os, 'read', return_value=read), \
                patch.object(inv.time, 'monotonic', side_effect=times) if times else patch.object(inv.time, 'monotonic', return_value=1), \
                patch.object(inv, 'atomic') as atomic:
            executor._supervise(copy.deepcopy(self.record), live, seconds, limit)
        return atomic.call_args.args[1]

    def test_explicit_stop_uses_original_scope_before_owned_wrapper_exit(self):
        executor, live, selector = self.supervisor()
        live['stop'].set()
        value = self.run_supervisor(executor, live, selector)
        self.scope.stop.assert_called_once()
        self.proc.kill.assert_not_called()
        self.assertEqual(value['state'], 'stopped')
        self.assertIs(value['native_domain_stop']['writer_stop_confirmed'], False)

    def test_authority_revocation_routes_same_scope(self):
        executor, live, selector = self.supervisor()
        executor.runtime_guard = Mock()
        watch = Mock()
        watch.snapshot.return_value = {'failure':'authority_revoked'}
        with patch.object(inv, 'AuthorityWatch', return_value=watch):
            value = self.run_supervisor(executor, live, selector)
        self.scope.stop.assert_called_once()
        self.assertEqual(value['stop_reason'], 'authority_revoked')

    def test_wall_timeout_routes_same_scope(self):
        executor, live, selector = self.supervisor()
        value = self.run_supervisor(executor, live, selector, seconds=1, times=[1,3])
        self.scope.stop.assert_called_once()
        self.assertEqual(value['state'], 'timed_out')

    def test_output_limit_routes_same_scope(self):
        executor, live, selector = self.supervisor()
        selector.select.return_value = [(SimpleNamespace(fileobj=self.proc.stdout,data='stdout'), None)]
        value = self.run_supervisor(executor, live, selector, limit=1, read=b'xx')
        self.scope.stop.assert_called_once()
        self.assertEqual(value['state'], 'output_limited')

    def test_eof_wait_timeout_routes_same_scope_without_extra_wait_budget(self):
        executor, live, selector = self.supervisor()
        selector.get_map.return_value = {}
        self.proc.poll.return_value = 0
        self.proc.wait.side_effect = subprocess.TimeoutExpired('fixed-wrapper', 1)
        value = self.run_supervisor(executor, live, selector)
        self.scope.stop.assert_called_once()
        self.proc.wait.assert_called_once()
        self.assertEqual(value['state'], 'timed_out')

    def test_natural_exit_still_requires_original_domain_receipt(self):
        executor, live, selector = self.supervisor()
        selector.get_map.return_value = {}
        self.proc.poll.return_value = 0
        value = self.run_supervisor(executor, live, selector)
        self.scope.stop.assert_called_once()
        self.assertEqual(value['state'], 'exited')

    def test_external_stop_without_child_wait_keeps_invocation_unknown(self):
        executor, live, selector = self.supervisor()
        live['stop'].set()
        def unresolved(record, proc):
            proc.poll.return_value = 0
            proc.returncode = -9
            return {'state':'unknown','child_wait_observed':False,'original_domain_empty':True}
        self.scope.stop.side_effect = unresolved
        value = self.run_supervisor(executor, live, selector)
        self.assertEqual(value['state'], 'outcome_unknown')
        self.assertFalse(value['native_domain_stop']['child_wait_observed'])

    def test_supervision_error_preserves_unknown_and_uses_scope_once(self):
        executor, live, selector = self.supervisor()
        selector.register.side_effect = OSError('synthetic')
        value = self.run_supervisor(executor, live, selector)
        self.scope.stop.assert_called_once()
        self.assertEqual(value['state'], 'outcome_unknown')

    def test_scope_failure_does_not_add_another_wait_budget(self):
        self.scope.stop.side_effect = ValueError('synthetic')
        inv._stop_unknown(self.record, self.proc, 'failure', self.scope)
        self.proc.kill.assert_called_once()
        self.proc.wait.assert_not_called()
        self.assertEqual(self.record['state'], 'outcome_unknown')

    def test_supervisor_failure_does_not_repeat_scope_cleanup_budget(self):
        executor, live, selector = self.supervisor()
        live['stop'].set()
        self.scope.stop.side_effect = subprocess.TimeoutExpired('fixed-wrapper',8)
        value = self.run_supervisor(executor,live,selector)
        self.scope.stop.assert_called_once()
        self.proc.wait.assert_not_called()
        self.assertEqual(value['state'],'outcome_unknown')

    def test_captured_both_streams_survive_native_stop_failure(self):
        executor, live, selector = self.supervisor()
        selector.select.return_value = [
            (SimpleNamespace(fileobj=self.proc.stdout,data='stdout'),None),
            (SimpleNamespace(fileobj=self.proc.stderr,data='stderr'),None)]
        self.scope.stop.side_effect = subprocess.TimeoutExpired('fixed-wrapper',8)
        original_read = inv.os.read
        pipe_chunks = iter((b'out',b'err'))
        def read(fd, size):
            return next(pipe_chunks) if size == 65536 else original_read(fd,size)
        with patch.object(inv.selectors,'DefaultSelector',return_value=selector), \
                patch.object(inv.os,'set_blocking'), patch.object(inv.os,'read',side_effect=read), \
                patch.object(inv.time,'monotonic',return_value=1), patch.object(inv,'atomic') as atomic:
            executor._supervise(copy.deepcopy(self.record),live,10,5)
        value = atomic.call_args.args[1]
        self.scope.stop.assert_called_once()
        self.proc.wait.assert_not_called()
        self.assertEqual(value['state'],'outcome_unknown')
        self.assertIsNone(value['stdout_sha256'])
        receipt = value['native_partial_capture']
        self.assertFalse(receipt['complete'])
        for name, expected in (('stdout',b'out'),('stderr',b'er')):
            row = receipt['streams'][name]
            self.assertEqual((self.root/row['path']).read_bytes(),expected)
            self.assertEqual(row['captured_sha256'],domain.sha(expected))
            self.assertEqual(row['stored_sha256'],domain.sha(expected))
            self.assertEqual(row['state'],'stored_partial')

    def test_partial_capture_collision_preserves_old_bytes_and_other_stream(self):
        executor, _, _ = self.supervisor()
        original = self.root/(self.record['invocation_id']+'.stdout.partial')
        original.write_bytes(b'original failed attempt')
        executor._preserve_native_partial(self.record,{'stdout':bytearray(b'new'),'stderr':bytearray(b'err')})
        self.assertEqual(original.read_bytes(),b'original failed attempt')
        rows = self.record['native_partial_capture']['streams']
        self.assertEqual(rows['stdout']['state'],'write_failed')
        self.assertIsNone(rows['stdout']['stored_sha256'])
        self.assertEqual(rows['stdout']['error'],'FileExistsError')
        self.assertEqual((self.root/rows['stderr']['path']).read_bytes(),b'err')
        self.assertEqual(rows['stderr']['state'],'stored_partial')

    def test_default_none_retains_existing_owned_process_stop(self):
        inv._stop_unknown(self.record, self.proc, 'failure')
        self.proc.kill.assert_called_once()
        self.proc.wait.assert_called_once_with(timeout=5)
        self.scope.stop.assert_not_called()
        self.assertNotIn('native_domain_stop', self.record)

    def test_popen_error_without_owned_handle_does_not_guess_domain(self):
        inv._stop_unknown(self.record, None, 'Popen error', self.scope)
        self.scope.stop.assert_not_called()
        self.assertEqual(self.record['state'], 'outcome_unknown')
        self.assertIsNone(self.record['exit_code'])

    def test_thread_initialization_error_calls_scope_for_actual_owned_handle(self):
        work = self.root/'work'; work.mkdir()
        journals = self.root/'journals'; journals.mkdir()
        reservations = self.root/'reservations'; reservations.mkdir()
        authority = dict(assignment_id='assignment-a',workspace_id='workspace-a',epoch=1,token=1)
        selection = {'adapter_id':'codex','agent_tool':'codex'}
        with patch.object(inv.ProcessExecutor, '_verify_pins'):
            executor = inv.ProcessExecutor(selection=selection,argv=['/fixed'],cwd=work,environment={},
                journal_root=journals,pinned_files={'/fixed':'a'*64},authorize=lambda a,p:True,
                launch_reservations=inv.LaunchReservations(reservations))
        executor.native_scope = self.scope  # Test hook only; constructor production check remains exact type.
        proposal = bounded_run_request(work_package_id='WP-A',assignment_id='assignment-a',
            baseline_sha='a'*40,prompt='fixed',timeout_seconds=1,max_output_bytes=1024)
        proposal.update(selection=selection,execution_authorized=False)
        with patch.object(inv.ProcessExecutor,'_verify_pins'), patch.object(inv.subprocess,'Popen',return_value=self.proc), \
                patch.object(inv.threading,'Thread',side_effect=RuntimeError('synthetic')):
            with self.assertRaises(RuntimeError): executor.start(operation_id='original',authority=authority,proposal=proposal)
        self.scope.stop.assert_called_once()
        self.assertEqual(executor._live,{})


class NativeExternalStopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.registration = dict(format='native-cgroup-registration/1',invocation_id='inv-'+'a'*64,
            binding_sha256='b'*64,intent_sha256='c'*64,review_sha256='d'*64,
            authority=dict(assignment_id='a',workspace_id='w',epoch=1,token=1),parent_identity=dict(device=1,inode=2),
            workspace='/p/.ai-org/workspaces/w',prompt_sha256=domain.PROMPT_SHA,expires_at='2026-12-07T23:59:59Z')
        self.scope = domain.NativeCgroupStopController.__new__(domain.NativeCgroupStopController)
        self.scope.root = self.root
        self.scope._registration = Mock(return_value=self.registration)
        self.scope._completed = Mock(side_effect=FileNotFoundError())
        self.record = {'invocation_id':self.registration['invocation_id']}

    def test_existing_unknown_stop_intent_does_not_send_again(self):
        domain.save_new(self.root,'external-stop-intent.json',{'original':'unknown'})
        proc = Mock()
        value = self.scope.stop(self.record,proc)
        proc.terminate.assert_not_called(); proc.kill.assert_not_called(); proc.wait.assert_not_called()
        self.assertEqual(value['state'],'unknown')
        self.assertFalse(value['child_wait_observed'])

    def test_missing_original_creation_cannot_kill_or_adopt_a_group(self):
        with patch.object(domain,'OwnedCgroup') as owned:
            value = self.scope.stop(self.record,None)
        owned.assert_not_called()
        self.assertEqual(value['state'],'unknown')
        self.assertFalse(value['original_domain_empty'])
        self.assertTrue((self.root/'external-stop-result.json').exists())

    def test_original_complete_receipt_does_not_signal(self):
        self.scope._completed.side_effect = None
        self.scope._completed.return_value = {'evidence_sha256':'e'*64}
        proc = Mock()
        value = self.scope.stop(self.record,proc)
        proc.terminate.assert_not_called(); proc.kill.assert_not_called()
        self.assertTrue(value['child_wait_observed'])
        self.assertFalse(value['writer_stop_confirmed'])
        self.assertEqual(value['state'],'domain_observed')

    def test_lost_wrapper_external_empty_is_never_child_wait(self):
        name = domain.validate_registration(self.registration)
        ident = dict(device=1,inode=10)
        domain.save_new(self.root,'domain-intent.json',dict(format='native-cgroup-intent/1',registration=self.registration,
            registration_sha256=domain.sha(domain.canonical(self.registration)),name=name))
        domain.save_new(self.root,'domain-created.json',dict(identity=ident,name=name))
        directory = self.root/'fake-cgroup'; directory.mkdir()
        fake = Mock(path=directory,fd=None)
        fake.name = name
        fake._read.side_effect = lambda key: b'populated 0\nfrozen 0\n' if key=='cgroup.events' else b''
        fake.close.side_effect = lambda: domain.os.close(fake.fd)
        with patch.object(domain,'OwnedCgroup',return_value=fake):
            value = self.scope.stop(self.record,None)
        fake._write.assert_called_once_with('cgroup.kill',b'1\n')
        self.assertTrue(value['original_domain_empty'])
        self.assertTrue(value['original_domain_removed'])
        self.assertFalse(value['child_wait_observed'])
        self.assertFalse(value['wrapper_wait_observed'])
        self.assertEqual(value['state'],'unknown')

    def test_domain_close_error_does_not_skip_owned_wrapper_or_result(self):
        name = domain.validate_registration(self.registration)
        ident = dict(device=1,inode=10)
        domain.save_new(self.root,'domain-intent.json',dict(format='native-cgroup-intent/1',registration=self.registration,
            registration_sha256=domain.sha(domain.canonical(self.registration)),name=name))
        domain.save_new(self.root,'domain-created.json',dict(identity=ident,name=name))
        directory = self.root/'fake-cgroup'; directory.mkdir()
        fake = Mock(path=directory,fd=None)
        fake.name = name
        fake._read.side_effect = lambda key: b'populated 0\nfrozen 0\n' if key=='cgroup.events' else b''
        def fail_close():
            domain.os.close(fake.fd)
            raise OSError('synthetic close')
        fake.close.side_effect = fail_close
        proc = Mock(returncode=None)
        proc.poll.return_value = None
        proc.wait.side_effect = [subprocess.TimeoutExpired('fixed',2),0]
        with patch.object(domain,'OwnedCgroup',return_value=fake):
            value = self.scope.stop(self.record,proc)
        proc.kill.assert_called_once()
        self.assertIn('OSError',value['cleanup_errors'])
        self.assertTrue((self.root/'external-stop-result.json').exists())
