import unittest
from clip_editorial import assess,run
S={"id":"aXJ_Ub1xbhw","artist":"Pitty","title":"Admirável Chip Novo"}
H={"reference_section":"documented_airplay_claim",**S}
R={"title":"Pitty - Admirável Chip Novo (Clipe Oficial)","author":"PittyVEVO"}
class EditorialTests(unittest.TestCase):
 def test_historical_official(self):self.assertEqual(assess(S,H,{},R,{}),"official_video_candidate")
 def test_topic(self):self.assertEqual(assess(S,H,{},{"title":S["title"],"author":"Pitty - Topic"},{}),"excluded_art_track")
 def test_nonclip(self):
  for label in ("Official Audio","Lyric Video","Ao Vivo","Live 1999","Visualizer","Bootleg","Piores Clipes","Cover Art"):
   self.assertEqual(assess(S,H,{},{"title":S["title"]+" "+label,"author":"PittyVEVO"},{}),"excluded_nonclip")
 def test_official_not_historical(self):self.assertEqual(assess(S,{}, {},R,{}),"hold_no_mtv_evidence")
 def test_unverified(self):self.assertEqual(assess(S,H,{},{"title":R["title"],"author":"Pitty fan"},{}),"hold_unverified_upload")
 def test_same_country_not_requirement(self):
  s={**S,"artist":"Japanese artist"};h={**s,"reference_section":"documented_airplay_claim"}
  self.assertEqual(assess(s,h,{},{"title":s["title"]+" Official Video","author":"JapaneseartistVEVO"},{}),"official_video_candidate")
 def test_no_approval(self):self.assertEqual(run([S],[H],{}, {S["id"]:R},{})["approved"],0)
