"""Prepare an isolated native overlay from genuine full-playback approvals only.
Never modifies the installed app, native checkout or TV.
"""
import argparse,hashlib,json,re,tempfile,os,shutil
from pathlib import Path
from editorial_export import build,render_tsv
def digest(raw):return hashlib.sha256(raw).hexdigest().upper()
def replace_once(s,old,new):
    if s.count(old)!=1:raise ValueError("native anchor drift: "+old)
    return s.replace(old,new,1)
def patch_schedule(source,hash_value):
    marker="internal static class MusicSchedule {"
    if source.count(marker)!=1 or "mtve-playlist.tsv" not in source:raise ValueError("schedule drift")
    if not re.fullmatch("[0-9A-F]{64}",hash_value):raise ValueError("invalid digest")
    head=source.split(marker)[0]
    return head+marker+'''
public static MusicClip[] Create() {
    try {
        string path=System.IO.Path.Combine(Tizen.Applications.Application.Current.DirectoryInfo.Resource,"mtve-editorial-approved.tsv");
        return MusicEditorialPool.Interleave(MusicEditorialPool.Load(path,"'''+hash_value+'''"),new Random());
    } catch(Exception e) {
        Tizen.Log.Warn("MTVE","editorial pool rejected: "+e.GetType().Name);
        return new MusicClip[0];
    }
}
} }
'''
def patch_screen(s):
    s=replace_once(s,"            if (active) return;\n            active = true;",
        """            if (active) return;
            if (clips.Length==0) {
                clips=MusicSchedule.Create(); index=0;
                if (clips.Length==0) { ShowNoEditorialPool(); return; }
            }
            active = true;""")
    s=replace_once(s,"        private void StartClip()\n        {\n            if (!active) return;",
        """        private void ShowNoEditorialPool()
        {
            active=false; blocked=true; loading=false;
            generation++;
            tick?.Stop(); tick=null;
            weather.Stop(); CoverTransition(); StopBumper(); HideCredits(); Release();
            ShowLoad(true);
            loadingStatus.Text="Acervo em revisao. Voltar: sair";
            NativeCore.Log("MTVE editorial pool unavailable");
        }
        private void StartClip()
        {
            if (!active) return;
            if (clips.Length==0) { ShowNoEditorialPool(); return; }""")
    s=replace_once(s,"        private void Next(bool naturalEnd = false)\n        {",
        """        private void Next(bool naturalEnd = false)
        {
            if (clips.Length==0) { ShowNoEditorialPool(); return; }""")
    s=replace_once(s,"            AdvanceIndex();\n            if(liveDirector",
        """            AdvanceIndex();
            if (clips.Length==0) { ShowNoEditorialPool(); return; }
            if(liveDirector""")
    return s
def stage(review,approvals,native,out,pool_source):
    result=build(review,approvals)
    if not result["ready"]:return result
    native=native.resolve();out=out.resolve()
    if out==native or native in out.parents:raise ValueError("output must be outside native checkout")
    if out.exists():raise FileExistsError(out)
    if not out.parent.is_dir():raise FileNotFoundError(out.parent)
    # Match the existing 1.6.22 UI shape. Never edit the input.
    schedule=(native/"Ui/MusicSchedule.cs").read_bytes()
    screen=(native/"Ui/MusicScreen.cs").read_bytes()
    manifest=(native/"tizen-manifest.xml").read_text(encoding="utf-8-sig")
    if 'version="1.6.22"' not in manifest:raise ValueError("native version drift")
    raw=render_tsv(result["rows"]).encode("utf-8")
    h=digest(raw)
    files={"Ui/MusicEditorialPool.cs":pool_source.read_bytes(),
           "Ui/MusicSchedule.cs":patch_schedule(schedule.decode("utf-8-sig"),h).encode("utf-8"),
           "Ui/MusicScreen.cs":patch_screen(screen.decode("utf-8-sig").replace("\r\n","\n")).encode("utf-8"),
           "res/mtve-editorial-approved.tsv":raw}
    info={"schema":1,"state":"isolated_overlay_not_built_or_deployed","approved":result["approved"],
          "region":result["region"],"playlist_sha256":h,"native_base_version":"1.6.22",
          "base_sha256":{"Ui/MusicSchedule.cs":digest(schedule),"Ui/MusicScreen.cs":digest(screen)},
          "files":{name:digest(data) for name,data in files.items()}}
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".editorial-stage-") as td:
        temp=Path(td)/"overlay";temp.mkdir()
        for name,data in files.items():
            p=temp/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        (temp/"stage-manifest.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf-8")
        os.rename(temp,out)
    return result
def main():
    p=argparse.ArgumentParser()
    for name in ("review","approvals","native","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    def load(path):return json.loads(path.read_text(encoding="utf-8-sig"))
    result=stage(load(a.review),load(a.approvals) if a.approvals.exists() else [],a.native,a.out,Path(__file__).resolve().parents[1]/"motion/MusicEditorialPool.cs")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"}))
    return 0 if result["ready"] else 2
if __name__=="__main__":raise SystemExit(main())
