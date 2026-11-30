import hashlib,tempfile,unittest
from pathlib import Path
from datetime import datetime,timezone
from local_rundown import rundown
from overlays import Arbiter
AT=datetime(2026,11,30,10,tzinfo=timezone.utc)
class LocalTests(unittest.TestCase):
    def test_local_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"a.mp4";p.write_bytes(b"fixture")
            e=dict(id="qa",artist="MTVE",title="QA",provider="local",approved=True,rights_basis="original",rights_evidence="fixture",file="a.mp4",sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            r=rundown([e,e,{**e,"id":"bad","approved":False}],root,AT,lambda _:2000)
            self.assertEqual(len(r["slots"]),1);self.assertEqual(r["rejected"],{"duplicate":1,"not_approved":1})
            self.assertEqual(r["slots"][0]["ends_at"],"2026-11-30T10:00:02+00:00")
    def test_empty(self):
        self.assertEqual(rundown([],Path("."),AT,lambda _:0)["slots"],[])
class OverlayTests(unittest.TestCase):
    def test_priority(self):
        a=Arbiter();self.assertEqual(a.step(0,True,30000,pending=("weather","credits")),"credits")
        self.assertEqual(a.step(500,True,29000,pending=("weather",)),"credits")
        self.assertIsNone(a.step(1000,True,28000,transition=True))
    def test_bumper(self):
        self.assertIsNone(Arbiter().step(0,True,60000,bumper=True,pending=("weather",)))
    def test_end_guard(self):
        self.assertIsNone(Arbiter().step(0,True,8000,pending=("weather",)))
    def test_expiry(self):
        a=Arbiter();a.step(0,True,30000,pending=("weather",))
        self.assertIsNone(a.step(8000,True,22000))
    def test_clock(self):
        a=Arbiter();a.step(10,False,0)
        with self.assertRaises(ValueError):a.step(9,False,0)
if __name__=="__main__":unittest.main()
