"""Non-author cancellation integration probes; sandbox-only imports."""
import copy
import hashlib
import json
import unittest
from unittest.mock import patch

import test_cancelled_launch as fixtures
from framework.adapters.invocation import ProcessExecutor
from framework.adapters.cancelled_launch import CancelledLaunchObserver
from framework.adapters.reconciliation import RecoveryController
from framework.local.launch_driver import atomic
from framework.local import handoff
from framework.local.storage import atomic_json
from framework.recovery.checkpoint import load_snapshot


class IndependentCancellationTests(unittest.TestCase):
    for name in ('setUp','initial','state','change','result','enable','event','claim',
                 'stop_owned','bound','start','finish','prepare_factory','bind','job',
                 'preserve','finished','intercept_launch','cancelled','prepared','recover','refused'):
        locals()[name]=getattr(fixtures.CancelledLaunchTests,name)
    del name

    def fresh(self, old, root=None):
        return ProcessExecutor(selection=old.selection,argv=old.argv,cwd=old.cwd,
            environment=old.environment,journal_root=root or old.root,pinned_files=old.pins,
            authorize=lambda *args: True,launch_reservations=old.reservations)

    def emit(self, **facts):
        print(json.dumps({'independent_cancelled_probe':self._testMethodName,**facts}),flush=True)

    def test_durable_cancellation_lost_response_recovers_without_spawn(self):
        job=self.job();calls=[]
        job['executor'].authorize=lambda *args: (calls.append(True) or len(calls)==1)
        def lose(path,value):
            atomic(path,value)
            if 'pre_spawn_cancellation' in value:raise OSError('lost response after durable cancellation')
        with patch('framework.adapters.invocation.atomic',side_effect=lose),self.intercept_launch(job,AssertionError('no spawn')) as spawned:
            with self.assertRaises(OSError):self.start(job)
        self.assertEqual(spawned,[])
        old=job['executor'];identity=next(old.root.glob('inv-*.json')).stem
        record=old.status(invocation_id=identity);self.assertIn('pre_spawn_cancellation',record)
        preserved=self.preserve(job,record)
        fresh=self.fresh(old)
        result=self.recover(job,record,CancelledLaunchObserver(fresh))
        self.assertTrue(result['recovery_ready']);self.assertFalse(result['execution_authorized'])
        self.assertEqual(len(load_snapshot(self.root/preserved['path'],preserved['manifest_sha256'])['context']['unknown_operations']),1)
        self.emit(spawn_calls=0,durable_cancellation_readback=True,original_unknown_retained=True)

    def test_new_executor_and_journal_cannot_rearm_shared_reservation(self):
        job,record,_=self.prepared();self.recover(job,record);old=job['executor']
        alternate=old.root.parent/'independent-alternate-journal';alternate.mkdir()
        fresh=self.fresh(old,alternate);original=job['executor'];job['executor']=fresh
        reservation=(old.reservations.root/'launches.json').read_bytes()
        with self.intercept_launch(job,AssertionError('cannot rearm')) as spawned:
            with self.assertRaises(ValueError):self.start(job,operation='new-journal-new-id')
        self.assertEqual(spawned,[]);self.assertEqual((old.reservations.root/'launches.json').read_bytes(),reservation)
        job['executor']=original
        self.emit(spawn_calls=0,new_journal_attempt_rejected=True,reservation_unchanged=True)

    def test_declared_external_effects_never_reach_observer(self):
        state=self.state();state['snapshot']['work_packages'][0]['external_effects']=['remote-write']
        state['snapshot']['authorizations'][0]['external_effects']=['remote-write'];atomic_json(self.store.path,state)
        job,record,_=self.prepared();before=self.store.path.read_bytes();calls=[]
        def observer(request):calls.append(request);raise AssertionError('external effects must block first')
        with self.assertRaises(ValueError):self.recover(job,record,observer)
        self.assertEqual(calls,[]);self.assertEqual(self.store.path.read_bytes(),before)
        self.emit(observer_calls=0,unknown_preserved=True,external_effects_not_fabricated=True)

    def test_other_unknown_is_preserved_without_observation(self):
        job,record,_=self.prepared();state=self.state()
        state['workspaces'][job['authority']['workspace_id']]['run']['unknown_operations'].append(
            dict(id='other-operation',intent='original immutable key',reconciliation='read original key'))
        atomic_json(self.store.path,state);before=self.store.path.read_bytes();calls=[]
        def observer(request):calls.append(request);raise AssertionError('other unknown must block first')
        with self.assertRaises(ValueError):self.recover(job,record,observer)
        self.assertEqual(calls,[]);self.assertEqual(self.store.path.read_bytes(),before)
        self.emit(observer_calls=0,unknown_count=2,store_unchanged=True)

    def test_store_commit_failure_preserves_unknown_then_original_retry_recovers(self):
        job,record,preserved=self.prepared();before=self.store.path.read_bytes()
        def fail(path,value):
            if path==self.store.path:raise OSError('store commit not durable')
            atomic_json(path,value)
        with patch('framework.local.handoff.atomic_json',side_effect=fail):
            with self.assertRaises(OSError):self.recover(job,record)
        self.assertEqual(self.store.path.read_bytes(),before)
        result=self.recover(job,record);self.assertTrue(result['recovery_ready'])
        prior=load_snapshot(self.root/preserved['path'],preserved['manifest_sha256'])
        self.assertEqual(len(prior['context']['unknown_operations']),1)
        self.emit(failed_commit_preserved_unknown=True,retry_recovery_ready=True,original_checkpoint_preserved=True)

    def test_observation_changes_after_first_read_cannot_commit(self):
        job,record,_=self.prepared();observer=CancelledLaunchObserver(job['executor']);calls=[]
        journal=job['executor']._path(record['invocation_id']);original=journal.read_bytes()
        def change(request):
            result=observer(request);calls.append(True)
            if len(calls)==1:
                mutated=json.loads(original);mutated['pre_spawn_cancellation']['launch_attempted']=True
                atomic(journal,mutated)
            return result
        before=self.store.path.read_bytes()
        with self.assertRaises(ValueError):self.recover(job,record,change)
        self.assertEqual(before,self.store.path.read_bytes());self.assertEqual(len(calls),1)
        self.emit(first_observation_calls=1,changed_receipt_rejected=True,store_unknown_unchanged=True)

    def test_completed_recovery_rejects_new_operation_identity(self):
        job,record,_=self.prepared();result=self.recover(job,record);before=self.store.path.read_bytes()
        controller=RecoveryController(job['executor'],observer=CancelledLaunchObserver(job['executor']))
        with self.assertRaises(ValueError):controller.reconcile(invocation_id=record['invocation_id'],operation_id='different-reconcile')
        self.assertEqual(before,self.store.path.read_bytes());self.assertEqual(self.recover(job,record),result)
        self.emit(same_operation_replayed=True,new_operation_rejected=True,state_unchanged=True)

    def test_unrelated_reservation_does_not_hide_unique_cancelled_reservation(self):
        job,record,_=self.prepared();p=job['executor'].reservations.root/'launches.json';value=json.loads(p.read_text())
        other=copy.deepcopy(value['intents'][0]);other['authority'].update(assignment_id='independent-other-assignment',workspace_id='independent-other-workspace')
        other['cwd']=str(job['executor'].cwd.parent/'independent-unrelated-cwd');other['invocation_id']='independent-unrelated-invocation'
        value['intents'].append(other);atomic(p,value);before=p.read_bytes()
        self.assertTrue(self.recover(job,record)['recovery_ready']);self.assertEqual(p.read_bytes(),before)
        self.emit(unique_overlap=True,unrelated_reservation_retained=True)

    def test_higher_fence_restores_actual_bytes_and_delivers_once(self):
        job,record=self.cancelled()
        # Pre-existing user work is fixture input; cancelled task never spawned.
        (job['cwd']/'src/base.txt').write_text('dirty tracked')
        (job['cwd']/'src/a').mkdir(exist_ok=True)
        (job['cwd']/'src/a/new.txt').write_text('unfinished untracked')
        preserved=self.preserve(job,record);result=self.recover(job,record)
        with self.assertRaises(ValueError):self.store.guard(job['authority'],'principal-a')
        successor=self.claim('c',wp='WP-A')
        self.assertGreater(successor['token'],job['authority']['token'])
        handoff.prepare_handoff(self.root,successor,'principal-c',self.state()['revision'],'independent-cancelled-takeover')
        target=self.root/self.state()['workspaces'][successor['workspace_id']]['path']
        self.assertEqual((target/'src/base.txt').read_text(),'dirty tracked')
        self.assertEqual((target/'src/a/new.txt').read_text(),'unfinished untracked')
        payload=dict(successor,path='src/a/new.txt',sha256=hashlib.sha256(b'unfinished untracked').hexdigest())
        submitted=self.change('submit',payload,actor='principal-c',op='independent-cancelled-deliver')
        self.assertFalse(submitted['operation']['result']['accepted'])
        before=self.store.path.read_bytes()
        self.assertTrue(self.change('submit',payload,actor='principal-c',op='independent-cancelled-deliver')['replayed'])
        self.assertEqual(self.store.path.read_bytes(),before);self.assertEqual(len(self.state()['deliveries']),1)
        self.assertEqual(self.recover(job,record),result)
        self.assertEqual(len(load_snapshot(self.root/preserved['path'],preserved['manifest_sha256'])['context']['unknown_operations']),1)
        self.emit(old_token=job['authority']['token'],new_token=successor['token'],restored_tracked_bytes=True,
                  restored_untracked_bytes=True,logical_delivery_count=1,engineering_accepted=False)
