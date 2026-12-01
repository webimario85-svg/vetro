import copy,json,unittest
from pathlib import Path
from activate_openings import command
class ActivateOpeningsTests(unittest.TestCase):
    def setUp(self):
        self.m=json.loads((Path(__file__).resolve().parents[1]/"assets/program-v4-manifest.json").read_text(encoding="utf-8-sig"))
    def test_exact_hashes_and_version(self):
        c=command(self.m)
        self.assertIn('version [1.6.25]',c)
        self.assertIn('result: not running',c)
        for r in self.m["programs"]:
            self.assertIn(r["video_sha256"].lower(),c)
            self.assertIn(r["video_sha256"],c)
            self.assertLess(c.index('sha256sum "$r/mtve-review-'+r["id"]+'.mp4"'),c.index('tmp=$(mktemp'))
    def test_unapproved(self):
        self.m["programs"][0]["approved"]=False
        with self.assertRaises(ValueError):command(self.m)
    def test_missing_playback(self):
        self.m["programs"][0]["tv_qa"]="pending"
        with self.assertRaises(ValueError):command(self.m)
    def test_missing_slot(self):
        self.m["programs"].pop()
        with self.assertRaises(ValueError):command(self.m)
    def test_invalid_hash(self):
        self.m["programs"][0]["video_sha256"]='invalid'
        with self.assertRaises(ValueError):command(self.m)
