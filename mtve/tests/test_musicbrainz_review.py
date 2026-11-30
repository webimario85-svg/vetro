import sqlite3,unittest
from musicbrainz_review import match,run
S={"id":"00000000001","artist":"Pitty","title":"Máscara"}
R={"id":"recording-a","artist-credit-phrase":"Pitty","title":"Mascara","tag-list":[{"name":"rock","count":"5"}]}
class Client:
    def __init__(self,records):self.records=records;self.calls=0
    def search_recordings(self,**kwargs):self.calls+=1;return {"recording-list":self.records}
class ReviewTests(unittest.TestCase):
    def test_identity(self):
        x=match(S,[R,{**R,"id":"other","title":"Other"}])
        self.assertEqual(x["status"],"review_unique_recording");self.assertFalse(x["approved"]);self.assertFalse(x["verified_video"])
    def test_ambiguous(self):self.assertEqual(match(S,[R,{**R,"id":"b"}])["status"],"review_ambiguous")
    def test_cache(self):
        with sqlite3.connect(":memory:") as db:
            c=Client([R]);self.assertEqual(run([S],db,c)["queried"],1);self.assertEqual(run([S],db,c)["cached"],1);self.assertEqual(c.calls,1)
    def test_error_stops(self):
        class Bad:
            def search_recordings(self,**kw):raise RuntimeError("blocked")
        with sqlite3.connect(":memory:") as db:self.assertEqual(run([S],db,Bad())["stopped"],"RuntimeError")
