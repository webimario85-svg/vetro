import unittest
from editorial_export import build
from clip_frame_review import compare
from PIL import Image
class EditorialExportTests(unittest.TestCase):
 def setUp(self):
  self.r={"id":"aXJ_Ub1xbhw","region":"BR","status":"official_video_candidate","video_url":"https://www.youtube.com/watch?v=aXJ_Ub1xbhw"}
  self.a={**self.r,"approved":True,"actual_video_verified":True,"review_evidence":"manual playback"}
 def test_no_fallback(self):self.assertFalse(build({"candidates":[self.r]},[])["ready"])
 def test_uninspected(self):self.assertEqual(build({"candidates":[self.r]},[{**self.a,"actual_video_verified":False}])["approved"],0)
 def test_verified_but_insufficient(self):
  result=build({"candidates":[self.r,self.r]},[self.a]);self.assertEqual(result["approved"],1);self.assertFalse(result["ready"])
 def test_static(self):
  frame=Image.new("RGB",(120,90),"red"); frame.paste("blue",(0,0,60,90))
  self.assertEqual(compare([frame]*3)["status"],"suspected_static")
 def test_diverse(self):
  frames=[Image.new("RGB",(120,90),c) for c in ("black","red","white")]
  self.assertEqual(compare(frames)["status"],"diverse_thumbnails");self.assertFalse(compare(frames)["actual_video_verified"])

 def test_blank_thumbnails(self):
  frame=Image.new("RGB",(120,90),"black")
  self.assertEqual(compare([frame]*3)["status"],"blank_thumbnails")
