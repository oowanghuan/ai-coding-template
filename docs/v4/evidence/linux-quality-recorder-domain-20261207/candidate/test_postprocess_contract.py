"""Prepared only; importing even this harness requires the future isolated suite.

No Docker, network, real recorder/checker, model, fixture approval or publication.
Route tests use the actual collector's exclusive/fsync writer on owned temp files.
They do not assert OS protection or substitute for the actual four-stage journey.
"""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest


@unittest.skipUnless(os.environ.get('V4_TEST_POSTPROCESS_CONTRACT')=='1','prepared, not runtime admission')
class PostprocessContractTests(unittest.TestCase):
    def setUp(self):
        path=Path(__file__).with_name('postprocess-harness.py')
        spec=importlib.util.spec_from_file_location('fixed_postprocess_harness',path)
        self.h=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.h)
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);root=Path(temp.name).resolve()
        self.h.T=root/'original';self.h.T.mkdir();self.h.OUTPUT=root/'output';self.h.OUTPUT.mkdir()
        self.target=self.h.OUTPUT/'collection';self.target.mkdir()
        from framework.quality.collector import save_new
        self.save_new=save_new

    def test_only_two_ordered_original_paths_route_to_distinct_exclusive_outputs(self):
        route=self.h.OutputRouter(self.save_new,self.target)
        route(self.h.T/'aggregation-intent.json',{'state':'intent'})
        route(self.h.T/'evidence.json',{'state':'complete'})
        self.assertEqual(list(self.h.T.iterdir()),[])
        self.assertEqual({p.name for p in self.target.iterdir()},{'aggregation-intent.json','evidence.json'})
        self.assertEqual(self.h.parse((self.target/'evidence.json').read_bytes()),{'state':'complete'})
        self.assertEqual(route.seen,[self.h.T/'aggregation-intent.json',self.h.T/'evidence.json'])

    def test_third_original_path_is_refused_before_any_write(self):
        route=self.h.OutputRouter(self.save_new,self.target)
        for path in (self.h.T/'trust.json',self.h.T/'records/stdout',self.h.T/'../evidence.json',Path('evidence.json')):
            with self.subTest(path=path),self.assertRaises(ValueError):route(path,{})
        self.assertEqual(route.seen,[]);self.assertEqual(list(self.target.iterdir()),[])

    def test_evidence_cannot_precede_original_aggregation_intent(self):
        route=self.h.OutputRouter(self.save_new,self.target)
        with self.assertRaises(ValueError):route(self.h.T/'evidence.json',{})
        self.assertEqual(route.seen,[])

    def test_duplicate_intent_refused_without_overwrite(self):
        route=self.h.OutputRouter(self.save_new,self.target)
        route(self.h.T/'aggregation-intent.json',{'original':True})
        original=(self.target/'aggregation-intent.json').read_bytes()
        with self.assertRaises(ValueError):route(self.h.T/'aggregation-intent.json',{'replacement':True})
        self.assertEqual((self.target/'aggregation-intent.json').read_bytes(),original)

    def test_existing_output_keeps_original_exclusive_failure(self):
        self.save_new(self.target/'aggregation-intent.json',{'old':True})
        old=(self.target/'aggregation-intent.json').read_bytes();route=self.h.OutputRouter(self.save_new,self.target)
        with self.assertRaises(FileExistsError):route(self.h.T/'aggregation-intent.json',{})
        self.assertEqual((self.target/'aggregation-intent.json').read_bytes(),old)
        with self.assertRaises(ValueError):route(self.h.T/'aggregation-intent.json',{})

    def test_partial_failed_write_is_not_retried_with_same_router(self):
        calls=[]
        def failing(path,value):
            calls.append(path);path.write_bytes(b'partial-original');raise OSError('synthetic fsync failure')
        route=self.h.OutputRouter(failing,self.target)
        with self.assertRaises(OSError):route(self.h.T/'aggregation-intent.json',{})
        with self.assertRaises(ValueError):route(self.h.T/'aggregation-intent.json',{})
        with self.assertRaises(ValueError):route(self.h.T/'evidence.json',{})
        self.assertEqual(len(calls),1);self.assertEqual((self.target/'aggregation-intent.json').read_bytes(),b'partial-original')

    def test_nonfixed_output_destination_is_refused(self):
        with self.assertRaises(ValueError):self.h.OutputRouter(self.save_new,self.h.OUTPUT/'another')

    def test_json_duplicates_and_output_limit_cannot_supply_complete_artifact(self):
        with self.assertRaises(ValueError):self.h.parse(b'{"state":"unknown","state":"complete"}')
        with self.assertRaises(ValueError):self.h.artifacts({'oversize':b'x'*(self.h.MAX_OUTPUT+1)})
