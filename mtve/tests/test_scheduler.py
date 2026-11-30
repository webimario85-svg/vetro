import unittest
from datetime import datetime,timezone,timedelta
from scheduler import BLOCKS,block_at,eligible,plan,parse_seeds,track
TZ=timezone(timedelta(hours=-3))
def at(h):return datetime(2026,11,30,h,tzinfo=TZ)
def row(i,artist=None,region="BR",genre="rock",year=1999,**kw):
    return dict(id=f"{i:011d}",artist=artist or f"Artist {i}",title=f"Track {i}",region=region,genre=genre,year=year,**kw)
class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.rows=[row(i,region="BR" if i%2 else "INT") for i in range(1,41)]
        self.allowed={x["id"] for x in self.rows}
    def test_full_day(self):
        self.assertEqual(sum(b.end-b.start for b in BLOCKS),24)
        for h in range(24):self.assertTrue(block_at(at(h)).start<=h<block_at(at(h)).end)
        self.assertEqual(block_at(at(9)).key,"mix-brasil")
    def test_naive_rejected(self):
        with self.assertRaises(ValueError):block_at(datetime(2026,11,30,9))
    def test_regional_block(self):
        x=plan(self.rows,self.allowed,at(9));self.assertTrue(all(c["region"]=="BR" for c in x["clips"]))
    def test_deterministic(self):
        self.assertEqual(plan(self.rows,self.allowed,at(14)),plan(list(reversed(self.rows)),self.allowed,at(14)))
    def test_allowlist_never_relaxes(self):
        allowed={self.rows[0]["id"]}
        self.assertEqual(len(plan(self.rows,allowed,at(9),count=10)["clips"]),1)
    def test_rejected_excluded(self):
        x=row(99,status="rejected");self.assertEqual(eligible([x],{x["id"]}),[])
    def test_no_eligible(self):
        with self.assertRaises(ValueError):plan(self.rows,set(),at(9))
    def test_recent_history(self):
        first=plan(self.rows,self.allowed,at(14),count=10)["clips"]
        nxt=plan(self.rows,self.allowed,at(14),history=first,count=10)["clips"]
        self.assertFalse({c["id"] for c in first}&{c["id"] for c in nxt})
    def test_artists(self):
        rows=[row(i,artist=f"A{i%5}") for i in range(30)]
        x=plan(rows,{c["id"] for c in rows},at(14))["clips"]
        for i,c in enumerate(x):self.assertNotIn(c["artist"],[r["artist"] for r in x[max(0,i-3):i]])
    def test_duplicate_recording(self):
        a=row(1);b={**a,"id":"00000000002"}
        self.assertEqual(len(plan([a,b],{a["id"],b["id"]},at(9))["clips"]),1)
    def test_genre_fallback_observable(self):
        rows=[row(1,region="INT",genre="unknown")]
        x=plan(rows,{rows[0]["id"]},at(9));self.assertEqual(x["relaxations"],{"mixed_fallback":1})
    def test_ranking_honest(self):
        self.assertEqual(plan(self.rows,self.allowed,at(18))["ranking_status"],"editorial_rotation_not_historical_chart")
    def test_parse(self):
        self.assertEqual(len(parse_seeds("00000000001\tA\tB\t1999\t\tBR\nbad")),1)
    def test_bad_count(self):
        with self.assertRaises(ValueError):plan(self.rows,self.allowed,at(9),count=0)
if __name__=="__main__":unittest.main()
