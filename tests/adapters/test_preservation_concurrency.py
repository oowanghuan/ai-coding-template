"""Same-Store live Worker during slow preservation; no model calls."""
import json
import copy
import threading
import time
import unittest
from unittest.mock import patch

import test_preservation as helpers
from framework.local import handoff
from framework.local.storage import authority_lock, atomic_json


class PreservationConcurrencyTests(unittest.TestCase):
    setUp=helpers.PreservationTests.setUp
    initial=helpers.PreservationTests.initial
    state=helpers.PreservationTests.state
    change=helpers.PreservationTests.change
    result=helpers.PreservationTests.result
    enable=helpers.PreservationTests.enable
    event=helpers.PreservationTests.event
    claim=helpers.PreservationTests.claim
    stop_owned=helpers.PreservationTests.stop_owned
    bound=helpers.PreservationTests.bound
    start=helpers.PreservationTests.start
    finish=helpers.PreservationTests.finish
    prepare_factory=helpers.PreservationTests.prepare_factory
    bind=helpers.PreservationTests.bind
    job=helpers.PreservationTests.job
    preserve=helpers.PreservationTests.preserve
    finished=helpers.PreservationTests.finished

    def running_independent(self):
        job=self.bound('c',program="from pathlib import Path;import time;Path('ready').touch();time.sleep(30)")
        job['request']['timeout_seconds']=30
        record=self.start(job)
        deadline=time.monotonic()+3
        while not (job['cwd']/'ready').exists() and time.monotonic()<deadline:time.sleep(.01)
        self.assertTrue((job['cwd']/'ready').exists())
        return job,record

    def slow_preservation(self,replay):
        job,record=self.finished()
        if replay:self.preserve(job,record)
        other,active=self.running_independent()
        name='check_workspace_snapshot' if replay else 'create_snapshot'
        original=getattr(handoff,name)
        def slow(*args,**kwargs):
            time.sleep(3.2)  # Exceeds the unchanged 2-second runtime guard freshness.
            return original(*args,**kwargs)
        try:
            with patch.object(handoff,name,side_effect=slow):result=self.preserve(job,record)
            observed=other['registry'].status('synthetic',active['invocation_id'])
            print(json.dumps({'preservation_concurrency':dict(path='replay' if replay else 'capture',
                delay_seconds=3.2,independent_state=observed['state'],stop_reason=observed.get('stop_reason'),
                checkpoint_preserved=result['provisional'],native_model_calls=0)}),flush=True)
            self.assertEqual(observed['state'],'running')
            self.assertFalse(result['recovery_ready'])
        finally:
            other['registry'].stop('synthetic',active['invocation_id']);self.finish(other,active)

    def test_slow_capture_does_not_stop_already_running_independent_worker(self):
        self.slow_preservation(False)

    def test_slow_replay_does_not_stop_already_running_independent_worker(self):
        self.slow_preservation(True)

    def revoke_during_preservation(self,replay):
        job,record=self.finished()
        if replay:self.preserve(job,record)
        other,active=self.running_independent();entered=threading.Event();release=threading.Event()
        name='check_workspace_snapshot' if replay else 'create_snapshot';original=getattr(handoff,name)
        results=[];errors=[]
        def slow(*args,**kwargs):
            entered.set()
            if not release.wait(10):raise TimeoutError('fixture release not received')
            return original(*args,**kwargs)
        def preserve():
            try:results.append(self.preserve(job,record))
            except Exception as error:errors.append(error)
        with patch.object(handoff,name,side_effect=slow):
            thread=threading.Thread(target=preserve);thread.start()
            try:
                self.assertTrue(entered.wait(5));started=time.monotonic()
                self.event('c','quota_limited')
                done=self.finish(other,active);elapsed=time.monotonic()-started
                self.assertEqual(done['stop_reason'],'authority_revoked');self.assertLess(elapsed,5)
                self.assertFalse(release.is_set())
                print(json.dumps({'preservation_revocation':dict(path='replay' if replay else 'capture',
                    stop_reason=done['stop_reason'],elapsed_seconds=elapsed,file_work_still_blocked=True,
                    writer_stop_confirmed=done['writer_stop_confirmed'])}),flush=True)
            finally:release.set();thread.join(15)
        self.assertFalse(thread.is_alive());self.assertEqual(errors,[])
        self.assertEqual(len(results),1);self.assertFalse(results[0]['recovery_ready'])
        self.assertTrue(self.state()['worker_runtime']['groups']['Q2']['limited'])

    def test_real_revocation_remains_timely_during_capture(self):
        self.revoke_during_preservation(False)

    def test_real_revocation_remains_timely_during_replay(self):
        self.revoke_during_preservation(True)

    def test_concurrent_other_worker_update_is_retained(self):
        job,record=self.finished();original=handoff.create_snapshot;updates=[]
        def capture(*args,**kwargs):
            self.event('c','heartbeat',source='concurrent-fixture')
            updates.append(self.state())
            return original(*args,**kwargs)
        with patch.object(handoff,'create_snapshot',side_effect=capture):self.preserve(job,record)
        current=self.state();during=updates[0]
        self.assertEqual(current['worker_runtime']['workers']['worker-c'],during['worker_runtime']['workers']['worker-c'])
        self.assertTrue(set(during['operations'])<=set(current['operations']))
        self.assertEqual(current['revision'],during['revision']+1)

    def test_contract_change_during_capture_keeps_artifact_without_stale_commit(self):
        job,record=self.finished();original=handoff.create_snapshot;updated=[]
        def changed(*args,**kwargs):
            result=original(*args,**kwargs)
            with authority_lock(self.root):
                state=self.store._read();wp=state['snapshot']['work_packages'][0]
                wp['forbidden_paths'].append('src/a/new.txt');wp['revision']+=1
                state['revision']+=1;state['snapshot']['project']['revision']+=1
                atomic_json(self.store.path,state);updated.append(self.store.path.read_bytes())
            return result
        with patch.object(handoff,'create_snapshot',side_effect=changed):
            with self.assertRaisesRegex(ValueError,'contract changed'):self.preserve(job,record)
        self.assertEqual(self.store.path.read_bytes(),updated[0])
        self.assertEqual(len(list((self.root/'.ai-org/checkpoints').iterdir())),1)
        workspace=self.state()['workspaces'][job['authority']['workspace_id']]
        self.assertEqual(workspace['state'],'unknown');self.assertNotIn('checkpoint',workspace)

    def test_replay_rechecks_owner_disable_after_file_verification(self):
        job,record=self.finished();self.preserve(job,record)
        original=handoff.check_workspace_snapshot;updated=[]
        def changed(*args,**kwargs):
            result=original(*args,**kwargs);self.event('a','disable')
            updated.append(self.store.path.read_bytes());return result
        with patch.object(handoff,'check_workspace_snapshot',side_effect=changed):
            with self.assertRaisesRegex(ValueError,'state changed'):self.preserve(job,record)
        self.assertEqual(self.store.path.read_bytes(),updated[0])
        self.assertEqual(self.state()['worker_runtime']['workers']['worker-a']['status'],'disabled')

    def test_concurrent_same_operation_commits_one_receipt_and_retains_both_artifacts(self):
        job,record=self.finished();original=handoff.create_snapshot;barrier=threading.Barrier(2)
        results=[];errors=[]
        def capture(*args,**kwargs):
            barrier.wait(8);return original(*args,**kwargs)
        def preserve():
            try:results.append(self.preserve(job,record))
            except Exception as error:errors.append(error)
        with patch.object(handoff,'create_snapshot',side_effect=capture):
            threads=[threading.Thread(target=preserve) for _ in range(2)]
            for thread in threads:thread.start()
            for thread in threads:thread.join(15)
        self.assertTrue(all(not t.is_alive() for t in threads));self.assertEqual(len(results),1)
        self.assertEqual(len(errors),1);self.assertIsInstance(errors[0],ValueError)
        self.assertIn('state changed',str(errors[0]))
        self.assertEqual(len(list((self.root/'.ai-org/checkpoints').iterdir())),2)
        self.assertEqual(len([o for o in self.state()['operations'].values() if o['action']=='provider-checkpoint']),1)
        self.assertEqual(self.preserve(job,record),results[0])

    def test_late_workspace_change_after_capture_does_not_publish_stale_pin(self):
        job,record=self.finished();original=handoff.create_snapshot
        def changed(*args,**kwargs):
            result=original(*args,**kwargs);(job['cwd']/'src/a/new.txt').write_text('late bytes');return result
        with patch.object(handoff,'create_snapshot',side_effect=changed):
            with self.assertRaisesRegex(ValueError,'workspace differs'):self.preserve(job,record)
        self.assertEqual(len(list((self.root/'.ai-org/checkpoints').iterdir())),1)
        self.assertNotIn('checkpoint',self.state()['workspaces'][job['authority']['workspace_id']])
        self.assertEqual((job['cwd']/'src/a/new.txt').read_text(),'late bytes')
