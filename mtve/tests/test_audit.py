import unittest,tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from director import Director
from grade_admin import default_grade,validate,resolve,save,load,export
TZ=timezone(timedelta(hours=-3))
def local(h,m=0):return datetime(2026,11,30,h,m,tzinfo=TZ)
def step(d,**kwargs):
    args=dict(local=local(9),now=1000,clip="a",instance=1,position=1000,remaining=60000,playing=True,approved=("credits","up-next","weather","countdown","program:disk"))
    args.update(kwargs);return d.step(**args)
class AuditTests(unittest.TestCase):
    def test_revoke(self):
        d=Director();self.assertEqual(step(d)["overlay"],"credits")
        self.assertIsNone(step(d,now=2000,approved=())["overlay"])
    def test_missing_upcoming(self):
        d=Director();self.assertEqual(step(d,position=25000,upcoming=True)["overlay"],"up-next")
        self.assertIsNone(step(d,position=26000,now=2000,upcoming=False)["overlay"])
    def test_restarted_same_clip(self):
        d=Director();step(d)
        self.assertEqual(step(d,now=2000,instance=2)["overlay"],"credits")
    def test_block_hold(self):
        d=Director();step(d)
        self.assertEqual(step(d,local=local(12),now=2000,boundary=True)["action"],"hold")
    def test_bumper_defers(self):
        d=Director();step(d)
        self.assertEqual(step(d,local=local(12),now=2000,boundary=True,bumper=True)["block"],"mix-brasil")
    def test_queue_matches_active_block(self):
        d=Director();step(d)
        rows=[dict(id=f"{i:011d}",artist=str(i),title=str(i),region="BR" if i<3 else "INT") for i in range(1,6)]
        self.assertEqual(d.queue(rows,{r["id"] for r in rows},local(12))["block"],"mix-brasil")
    def test_minutes(self):
        grade=default_grade();grade[1]["end"]=550;grade[2]["start"]=550
        self.assertEqual(resolve(grade,local(9,5)).key,"bom-dia")
        self.assertEqual(step(Director(grade),local=local(9,10))["block"],"mix-brasil")
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"draft.json";q=Path(t)/"grade.tsv";save(p,default_grade())
            self.assertEqual(load(p),default_grade());export(q,load(p))
            self.assertTrue(q.read_text().startswith("MTVE-GRADE-1\n"))
    def test_malformed_grade(self):
        r=default_grade();r[0]["key"]=[]
        with self.assertRaises(ValueError):validate(r)
    def test_late_credits(self):
        self.assertIsNone(step(Director(),position=20000)["overlay"])
