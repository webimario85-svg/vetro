import unittest
from clip_editorial import run
S={"id":"aXJ_Ub1xbhw","artist":"Pitty","title":"Admiravel Chip Novo","region":"BR","year":2003,"director":""}
H={**S,"reference_section":"documented_airplay_claim"}
R={"title":"Pitty - Admiravel Chip Novo (Clipe Oficial)","author":"PittyVEVO"}
URL="https://www.youtube.com/watch?v="+S["id"]
class PlaybackObservationsTests(unittest.TestCase):
 def review(self,status,url=URL):
  return run([S],[H],{},{S["id"]:R},{},[{"id":S["id"],"url":url,"status":status}])
 def test_unavailable_overrides_official(self):
  r=self.review("unavailable")
  self.assertEqual(r["counts"],{"excluded_playback_unavailable":1})
  self.assertEqual(r["candidates"],[])
 def test_visual_sample_not_approval(self):
  r=self.review("visual_sample_pass")
  self.assertEqual(len(r["candidates"]),1)
  self.assertEqual(r["approved"],0)
  self.assertFalse(r["candidates"][0]["approved"])
 def test_wrong_url_ignored(self):
  self.assertEqual(len(self.review("unavailable","https://www.youtube.com/watch?v=00000000000")["candidates"]),1)
