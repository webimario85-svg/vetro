import unittest
from historical_match import enrich
class HistoricalMatchTests(unittest.TestCase):
 def test_exact_identity(self):
  manifest={"sources":[{"url":"https://example.org","kind":"vmb_nomination_report","event":"1995","songs":[["Pitty","Máscara"]]}]}
  rows=[{"id":"a","artist":"Pitty","title":"Mascara"},{"id":"b","artist":"Pitty","title":"Mascara ao vivo"},{"id":"c","artist":"Other","title":"Mascara"}]
  out,stats=enrich(rows,manifest)
  self.assertEqual(stats["matched_songs"],1)
  self.assertEqual(stats["matched_uploads"],1)
  self.assertEqual(out[0]["historical_evidence"][0]["kind"],"vmb_nomination_report")
  self.assertNotIn("historical_evidence",out[1])
  self.assertNotIn("historical_evidence",out[2])
  self.assertNotIn("historical_evidence",rows[0])
