"""Build an isolated overlay for explicitly approved, TV-tested narrated openings."""
import argparse,hashlib,json,re
from pathlib import Path
KEYS=("madrugada","bom-dia","mix-brasil","disk","hits","top10","flashback","volume","interval")
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def approved_assets(manifest,resource):
    if manifest.get("status")!="nine_user_approved_tv_playback_pass":raise ValueError("approval status")
    rows=manifest["programs"]
    if len(rows)!=len(KEYS) or {r["id"] for r in rows}!=set(KEYS):raise ValueError("opening coverage")
    result={}
    for r in rows:
        key=r["id"];h=r["video_sha256"]
        if r.get("approved") is not True or r.get("tv_qa")!="PLAY_FINISHED_PASS" or r.get("review",{}).get("decision")!="approved" or r.get("review",{}).get("reviewer")!="user" or not re.fullmatch("[A-F0-9]{64}",h):raise ValueError("missing explicit approval "+key)
        name="video/mtve-review-"+key+".mp4"
        if digest(resource/name)!=h:raise ValueError("asset hash mismatch "+key)
        result[key]=(name,h)
    return result
def once(s,a,b):
    if s.count(a)!=1:raise ValueError("source drift "+a)
    return s.replace(a,b,1)
def generate(assets,template):
    a=template.index("    private static readonly Dictionary")
    b=template.index("    private readonly string root,data;",a)
    entries=",\n".join('        {"'+key+'",new[]{"'+assets[key][0]+'","'+assets[key][1]+'"}}' for key in KEYS)
    return template[:a]+'    private static readonly Dictionary<string,string[]> Assets=new Dictionary<string,string[]> {\n'+entries+'\n    };\n'+template[b:]
def patch_screen(s):
    return once(s,"            else if (naturalEnd && playedMs >= BumperIntervalMs) StartBumper();",
"""            else if (naturalEnd && playedMs >= BumperIntervalMs) {
                string interval=null;
                if(liveDirector && openings!=null) {
                    try {interval=openings.ResolveInterval(naturalEnd,playedMs,BumperIntervalMs);}
                    catch(Exception ex){NativeCore.Log("MTVE interval rejected "+ex.GetType().Name);}
                }
                if(interval!=null) StartBumper(interval,"interval");
                else StartBumper();
            }""")
def main():
    p=argparse.ArgumentParser()
    for k in ("native","manifest","template","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();native=a.native.resolve();out=a.out.resolve()
    if out==native or native in out.parents or out.exists():raise ValueError("fresh isolated overlay required")
    assets=approved_assets(json.loads(a.manifest.read_text(encoding="utf-8-sig")),native/"res")
    ver=(native/"tizen-manifest.xml").read_text(encoding="utf-8-sig")
    ver=once(ver,'version="1.6.24"','version="1.6.25"')
    screen=patch_screen((native/"Ui/MusicScreen.cs").read_text(encoding="utf-8-sig"))
    opening=generate(assets,a.template.read_text(encoding="utf-8-sig"))
    out.mkdir();(out/"Ui").mkdir();(out/"approvals").mkdir()
    for name,value in {"Ui/MusicProgramOpening.cs":opening,"Ui/MusicScreen.cs":screen,"tizen-manifest.xml":ver}.items():(out/name).write_text(value,encoding="utf-8")
    for key,(_,h) in assets.items():(out/"approvals"/("mtve-opening-approved-"+key)).write_text(h+"\n",encoding="ascii")
    print("APPROVED_OVERLAY_PASS 8 programs + interval; runtime markers not deployed")
if __name__=="__main__":main()
