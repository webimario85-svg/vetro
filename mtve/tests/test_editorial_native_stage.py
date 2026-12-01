import tempfile,unittest,json
from pathlib import Path
from editorial_native_stage import stage,patch_schedule,patch_screen,digest
from editorial_export import render_tsv
class NativeEditorialStageTests(unittest.TestCase):
    def test_unapproved_does_not_touch_source_or_output(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);out=root/"overlay"
            r=stage({"candidates":[]},[],root/"missing",out,root/"missing.cs")
            self.assertFalse(r["ready"]);self.assertFalse(out.exists())
    def test_no_legacy_fallback(self):
        src="using System;\nnamespace OmegaTube.Ui {\ninternal static class MusicSchedule { public static void Old() { var p = \"mtve-playlist.tsv\"; } } }"
        result=patch_schedule(src,"A"*64)
        self.assertNotIn("mtve-playlist.tsv",result)
        self.assertIn("return new MusicClip[0]",result)
        self.assertIn("A"*64,result)
    def test_drift_rejected(self):
        with self.assertRaises(ValueError):patch_schedule("wrong","A"*64)
        with self.assertRaises(ValueError):patch_screen("wrong")
    def test_unknown_year_preserved(self):
        self.assertEqual(render_tsv([{"id":"00000000001","artist":"Artist","title":"Song","year":0,"director":"","region":"BR"}]),"00000000001\tArtist\tSong\t0\t\tBR\n")
    def test_isolated_overlay_and_source_integrity(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);native=root/"native";ui=native/"Ui";ui.mkdir(parents=True)
            sched='using System;\nnamespace OmegaTube.Ui { internal static class MusicSchedule { string old = "mtve-playlist.tsv"; } }'
            screen='\n'.join(['            if (active) return;','            active = true;','        private void StartClip()','        {','            if (!active) return;','        private void Next(bool naturalEnd = false)','        {','            AdvanceIndex();','            if(liveDirector'])
            (ui/"MusicSchedule.cs").write_text(sched,encoding="utf-8")
            (ui/"MusicScreen.cs").write_text(screen,encoding="utf-8")
            (native/"tizen-manifest.xml").write_text('<manifest version="1.6.22"/>',encoding="utf-8")
            pool=root/"pool.cs";pool.write_text("// synthetic QA",encoding="utf-8")
            rows=[{"id":str(i).zfill(11),"artist":"Synthetic QA","title":"Test","year":0,"director":"","region":"BR" if i<20 else "INT","status":"official_video_candidate","video_url":"https://www.youtube.com/watch?v="+str(i).zfill(11)} for i in range(40)]
            approvals=[{**r,"approved":True,"actual_video_verified":True,"review_evidence":"synthetic fixture, not a real clip"} for r in rows]
            out=root/"overlay";before={p.name:p.read_bytes() for p in ui.iterdir()}
            self.assertTrue(stage({"candidates":rows},approvals,native,out,pool)["ready"])
            info=json.loads((out/"stage-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(info["playlist_sha256"],digest((out/"res/mtve-editorial-approved.tsv").read_bytes()))
            self.assertEqual(info["approved"],40)
            self.assertNotIn("mtve-playlist.tsv",(out/"Ui/MusicSchedule.cs").read_text(encoding="utf-8"))
            self.assertEqual({p.name:p.read_bytes() for p in ui.iterdir()},before)
            with self.assertRaises(FileExistsError):stage({"candidates":rows},approvals,native,out,pool)
