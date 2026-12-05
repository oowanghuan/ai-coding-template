"""Schema reuse never reuses a task validation or hides schema edits."""
import copy
from datetime import timedelta
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator
from framework.core import protocol


class ValidationCacheTests(unittest.TestCase):
    def setUp(self):
        protocol._schema_validator.cache_clear()
        self.addCleanup(protocol._schema_validator.cache_clear)
        self.schema=protocol.load_json(protocol.SCHEMA_PATH)
        self.snapshot=protocol.load_json(Path(__file__).resolve().parents[2]/'examples/protocol/in-progress.json')

    def test_reuses_schema_but_validates_each_distinct_snapshot(self):
        original=Draft202012Validator.check_schema
        with patch.object(Draft202012Validator,'check_schema',wraps=original) as checked:
            self.assertEqual(protocol.schema_errors(self.snapshot),[])
            invalid=copy.deepcopy(self.snapshot);invalid['project']['profile']='not-a-profile'
            self.assertTrue(protocol.schema_errors(invalid))
            self.assertEqual(protocol.schema_errors(self.snapshot),[])
            self.assertEqual(checked.call_count,1)

    def test_content_change_recompiles_and_invalid_schema_still_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'schema.json';path.write_text(json.dumps(self.schema))
            with patch.object(protocol,'SCHEMA_PATH',path):
                self.assertEqual(protocol.schema_errors(self.snapshot),[])
                altered=copy.deepcopy(self.schema);altered['not']={};path.write_text(json.dumps(altered))
                self.assertTrue(protocol.schema_errors(self.snapshot))
                altered['type']='invalid-type';path.write_text(json.dumps(altered))
                from jsonschema.exceptions import SchemaError
                with self.assertRaises(SchemaError):protocol.schema_errors(self.snapshot)
                path.write_text(json.dumps(self.schema));self.assertEqual(protocol.schema_errors(self.snapshot),[])

    def test_schema_cache_is_bounded_and_lease_expiry_is_fresh(self):
        for index in range(6):
            schema=copy.deepcopy(self.schema);schema['title']='fixture-'+str(index)
            protocol._schema_validator(json.dumps(schema,sort_keys=True))
        self.assertLessEqual(protocol._schema_validator.cache_info().currsize,4)
        # The same snapshot validated at a later time must not reuse an old GO.
        assignment=self.snapshot['assignments'][0]
        deadline=protocol.timestamp(assignment['lease_expires_at'])
        before=(deadline-timedelta(seconds=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
        current=protocol.validate(self.snapshot,before)
        expired=protocol.validate(self.snapshot,assignment['lease_expires_at'])
        error='inactive-lease:'+assignment['id']
        self.assertNotIn(error,current)
        self.assertIn(error,expired)
