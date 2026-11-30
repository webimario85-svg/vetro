import unittest
from curation_export import tags,enrich
class CurationTests(unittest.TestCase):
    def test_tags(self):
        self.assertEqual(tags("Alternative rock / pop"),["alternative","pop","rock"])
        self.assertEqual(tags("rockabilly"),[])
    def test_exact_identity(self):
        seed={"id":"00000000001","artist":"Pitty","title":"Mascara"}
        match={**seed,"title":"Máscara","genre":"rock"}
        self.assertEqual(enrich([seed],[match]),{seed["id"]:["rock"]})
        self.assertEqual(enrich([seed],[{**match,"artist":"Other"}]),{})
        self.assertEqual(enrich([seed],[{**match,"status":"rejected"}]),{})
        self.assertEqual(enrich([seed],[match,match]),{})
