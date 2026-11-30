import unittest
from video_url_review import assess,resources,reconcile
S={"id":"aXJ_Ub1xbhw","artist":"Pitty","title":"Admirável Chip Novo"}
R={"id":"r1","title":"Admiravel Chip Novo","artist-credit":[{"name":"Pitty"}]}
class URLTests(unittest.TestCase):
 def test_exact(self):
  x=assess([S],{"urls":[{"resource":resources([S])[0],"relations":[{"type":"stream for free","recording":R}]}]})[0]
  self.assertEqual(x["status"],"url_relationship_candidate");self.assertFalse(x["approved"])
 def test_conflict(self):
  x=assess([S],{"urls":[{"resource":resources([S])[0],"relations":[{"recording":{**R,"title":"Other"}}]}]})[0]
  self.assertEqual(x["status"],"review_required")
 def test_missing(self):self.assertEqual(assess([S],{"urls":[]})[0]["status"],"no_url_match")

 def test_cached_mbid(self):
  rows=assess([S],{"urls":[{"resource":resources([S])[0],"relations":[{"recording":{"id":"r1","title":S["title"]}}]}]})
  cached={S["id"]:{"seed_artist":S["artist"],"seed_title":S["title"],"candidates":[{"mbid":"r1","artist":S["artist"],"title":S["title"]}]}}
  self.assertEqual(reconcile(rows,cached)[0]["status"],"url_relationship_candidate")
  self.assertFalse(rows[0]["approved"])
 def test_multiple_mbid(self):
  rows=assess([S],{"urls":[{"resource":resources([S])[0],"relations":[{"recording":R},{"recording":{**R,"id":"r2","artist-credit":[]}}]}]})
  self.assertEqual(rows[0]["status"],"review_required")