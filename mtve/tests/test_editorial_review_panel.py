import unittest
from editorial_review_panel import decide,page,CHECKS
class ReviewPanelTests(unittest.TestCase):
 def setUp(self):
  self.r={"id":"aXJ_Ub1xbhw","artist":"Pitty","title":"Admirável Chip Novo","region":"BR","status":"official_video_candidate","video_url":"https://www.youtube.com/watch?v=aXJ_Ub1xbhw","historical_source":"https://example.com/history"}
 def test_requires_all_checks(self):
  for omitted in CHECKS:
   with self.assertRaises(ValueError):decide(self.r,{"decision":"approve","note":"Watched",**{k:"yes" for k in CHECKS if k!=omitted}})
 def test_explicit_approval(self):
  self.assertTrue(decide(self.r,{"decision":"approve","note":"Watched complete video",**{k:"yes" for k in CHECKS}})["actual_video_verified"])
 def test_hold_never_approves(self):
  self.assertFalse(decide(self.r,{"decision":"hold"})["approved"])
 def test_reject_needs_reason(self):
  with self.assertRaises(ValueError):decide(self.r,{"decision":"reject"})
 def test_wrong_status(self):
  with self.assertRaises(ValueError):decide({**self.r,"status":"excluded_nonclip"},{"decision":"hold"})
 def test_html_escapes(self):
  body=page({"candidates":[{**self.r,"artist":"<script>"}]},[],"token")
  self.assertIn("&lt;script&gt;",body);self.assertNotIn("<script>",body)
  self.assertIn("Exportação bloqueada",body)
