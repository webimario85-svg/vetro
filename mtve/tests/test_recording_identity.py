import unittest
from recording_identity import assess,video_id,isrcs
S={"id":"abcdefghijk","artist":"Pitty","title":"Máscara","year":2003}
C={"mbid":"a","artist":"Pitty","title":"Mascara","first_release":"2003","isrcs":["BRABC0300001"],"urls":[]}
def review(*cs):return {"candidates":cs}
class IdentityTests(unittest.TestCase):
    def test_url(self):
        self.assertEqual(video_id("https://www.youtube.com/watch?v=abcdefghijk"),S["id"])
        self.assertIsNone(video_id("https://youtube.com.evil.test/watch?v=abcdefghijk"))
        self.assertIsNone(video_id("https://youtube.com/watch?v=abcdefghijk&v=zzzzzzzzzzz"))
    def test_isrc(self):
        self.assertEqual(isrcs(["BR-ABC-03-00001","bad"]),{"BRABC0300001"})
        r=assess(S,review(C),{"id":S["id"],"isrc":"BRABC0300001"})
        self.assertEqual(r["status"],"isrc_recording_candidate")
        self.assertFalse(r["verified_video"])
    def test_exact_url(self):
        r=assess(S,review({**C,"urls":["https://youtu.be/abcdefghijk"]}),{})
        self.assertEqual(r["status"],"exact_url_candidate");self.assertFalse(r["approved"])
    def test_ambiguous(self):
        r=assess(S,review(C,{**C,"mbid":"b","first_release":"2009"}),{})
        self.assertEqual(r["status"],"review_required");self.assertEqual(r["candidates"][0]["mbid"],"a")
    def test_wrong_metadata(self):
        self.assertEqual(assess(S,review(C),{"id":"wrong","isrc":"BRABC0300001"})["status"],"review_required")
    def test_exclusion(self):
        self.assertEqual(assess(S,review(C),{"id":S["id"],"is_live":True})["status"],"excluded_video")
    def test_variant(self):
        self.assertTrue(assess(S,review({**C,"disambiguation":"live"}),{})["candidates"][0]["variant_hint"])
    def test_conflict(self):
        r=assess(S,review({**C,"urls":["https://youtu.be/abcdefghijk"]}),{"id":S["id"],"isrc":"BRABC0300002"})
        self.assertEqual(r["status"],"review_required")
