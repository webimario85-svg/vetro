import tempfile,unittest,hashlib
from pathlib import Path
from datetime import datetime,timezone,timedelta
from admission import evaluate,validate
NOW=datetime(2026,11,30,tzinfo=timezone.utc)
class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name)
        self.media=self.root/"original.mp4";self.media.write_bytes(b"synthetic hash fixture")
        self.row=dict(id="local-1",artist="MTVE",title="QA",approved=True,provider="local",rights_basis="original",rights_evidence="fixture",file="original.mp4",sha256=hashlib.sha256(self.media.read_bytes()).hexdigest())
        self.yt=dict(id="00000000001",artist="A",title="T",approved=True,provider="youtube_embed",rights_basis="provider_authorized",rights_evidence="fixture",embed_allowed=True,verified_at=NOW.isoformat())
    def tearDown(self):self.t.cleanup()
    def check(self,row,health=None):return validate(row,self.root,NOW,health or {})
    def test_empty(self):self.assertFalse(evaluate([],self.root,NOW,{})["ready"])
    def test_local(self):self.assertEqual(self.check(self.row),"eligible")
    def test_hash(self):self.media.write_bytes(b"changed");self.assertEqual(self.check(self.row),"hash_mismatch")
    def test_unapproved(self):self.assertEqual(self.check({**self.row,"approved":False}),"not_approved")
    def test_rights(self):self.assertEqual(self.check({**self.row,"rights_evidence":""}),"rights_missing")
    def test_path(self):self.assertEqual(self.check({**self.row,"file":"../outside.mp4"}),"unsafe_path")
    def test_provider_gate(self):self.assertEqual(self.check(self.yt,{"youtube_embed":"blocked"}),"provider_unavailable")
    def test_unverified(self):self.assertEqual(self.check(self.yt),"provider_unavailable")
    def test_embed(self):self.assertEqual(self.check(self.yt,{"youtube_embed":"verified"}),"eligible")
    def test_stale(self):self.assertEqual(self.check({**self.yt,"verified_at":(NOW-timedelta(days=8)).isoformat()},{"youtube_embed":"verified"}),"verification_stale")
    def test_duplicate(self):
        r=evaluate([self.row,self.row],self.root,NOW,{},2)
        self.assertFalse(r["ready"]);self.assertEqual(r["eligible_count"],1)
    def test_no_local_provider_rights(self):self.assertEqual(self.check({**self.row,"rights_basis":"provider_authorized"}),"local_rights_missing")
if __name__=="__main__":unittest.main()
