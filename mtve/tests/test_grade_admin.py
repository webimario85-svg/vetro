import unittest,tempfile,json
from pathlib import Path
from grade_admin import default_grade,validate,save
class GradeTests(unittest.TestCase):
    def test_default(self): self.assertEqual(validate(default_grade())[-1]["end"],1440)
    def test_gap(self):
        r=default_grade();r[1]["start"]+=1
        with self.assertRaises(ValueError):validate(r)
    def test_overlap(self):
        r=default_grade();r[1]["start"]-=1
        with self.assertRaises(ValueError):validate(r)
    def test_unknown(self):
        r=default_grade();r[0]["key"]="unknown"
        with self.assertRaises(ValueError):validate(r)
    def test_save(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"grade.json";save(p,default_grade())
            self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["mode"],"draft")
    def test_incomplete(self):
        with self.assertRaises(ValueError):validate(default_grade()[:-1])
