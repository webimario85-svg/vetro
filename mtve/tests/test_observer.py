import tempfile,unittest
from pathlib import Path
from observer import parse,save,report
from datetime import datetime

def snap(lines):
    return dict(session="fixture-session",mtime=1796041979,last_offset=40,lines=lines)
class ObserverTests(unittest.TestCase):
    def test_only_confirmed(self):
        s=snap(["[ 1.000] app: MTVE loader -> clip 00000000001","[ 2.000] app: MTVE first frame -> transparent","[ 3.000] app: MTVE first frame -> transparent","[ 4.000] app: MTVE loader -> clip 00000000002","[ 5.000] yt: x: playability LOGIN_REQUIRED"])
        ev,blocked=parse(s);self.assertEqual(len(ev),1);self.assertEqual(ev[0]["clip_id"],"00000000001");self.assertEqual(blocked,{"00000000002"})
    def test_replacement_and_bumper(self):
        s=snap(["[ 1.000] app: MTVE loader -> clip 00000000001","[ 2.000] app: MTVE loader -> clip 00000000002","[ 3.000] app: MTVE first frame -> transparent","[ 4.000] app: MTVE loader -> clip 00000000003","[ 5.000] app: MTVE bumper -> loader (UI timer)","[ 6.000] app: MTVE first frame -> transparent"])
        ev,_=parse(s);self.assertEqual([e["clip_id"] for e in ev],["00000000002"])
    def test_idempotent(self):
        s=snap(["[ 1.000] app: MTVE loader -> clip 00000000001","[ 2.000] app: MTVE first frame -> transparent"])
        ev,_=parse(s)
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"obs.sqlite3";self.assertEqual(save(path,ev),(1,1));self.assertEqual(save(path,ev),(0,1))
    def test_no_promotion(self):
        s=snap(["[ 1.000] app: MTVE loader -> clip 00000000002","[ 2.000] app: MTVE first frame -> transparent"])
        seed=dict(id="00000000001",artist="A",title="T",region="BR",year=1999)
        other=dict(id="00000000002",artist="B",title="U",region="BR",year=1999)
        with tempfile.TemporaryDirectory() as t:
            r=report(s,[other],[seed],Path(t)/"obs.sqlite3",datetime.fromisoformat("2026-11-30T09:00:00-03:00"))
        self.assertEqual(r["observed_in_seed_pool"],0);self.assertEqual(r["candidate_promotion"],0);self.assertEqual(r["planned_count"],1)
    def test_inconsistent(self):
        with self.assertRaises(ValueError):parse(snap(["[41.000] app: MTVE first frame -> transparent"]))
if __name__=="__main__":unittest.main()
