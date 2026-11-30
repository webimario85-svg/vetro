"""Local-only rundown for approved original/licensed media. No provider calls."""
from datetime import datetime, timedelta
from pathlib import Path
import argparse,json,subprocess,math
from admission import validate
from scheduler import block_at,norm

def inspect(path,ffprobe):
    p=subprocess.run([ffprobe,"-v","error","-show_streams","-show_format","-of","json",str(path)],capture_output=True,text=True,timeout=20,check=True)
    data=json.loads(p.stdout)
    video=next((s for s in data["streams"] if s["codec_type"]=="video"),None)
    audio=next((s for s in data["streams"] if s["codec_type"]=="audio"),None)
    duration=float(data["format"]["duration"])
    if not math.isfinite(duration) or not 0<duration<=3600 or not video or not audio:
        raise ValueError("invalid media")
    if video["codec_name"]!="h264" or audio["codec_name"]!="aac" or video.get("pix_fmt")!="yuv420p":
        raise ValueError("unsupported TV profile")
    if video["width"]>3840 or video["height"]>2160:
        raise ValueError("dimensions")
    return round(duration*1000)

def rundown(entries,root,at,probe,count=10):
    if not 1<=count<=40:raise ValueError("count")
    block=block_at(at);pool=[];seen=set();rejected={}
    for e in entries:
        reason=validate(e,root,at,{})
        if reason!="eligible" or e.get("provider")!="local":
            reason=reason if reason!="eligible" else "not_local"
        elif e["id"] in seen:reason="duplicate"
        else:
            try:
                ms=probe((root/e["file"]).resolve())
                if not isinstance(ms,int) or ms<=0:raise ValueError("duration")
                pool.append((e,ms));seen.add(e["id"]);continue
            except (ValueError,KeyError,OSError,subprocess.SubprocessError):reason="media_probe_failed"
        rejected[reason]=rejected.get(reason,0)+1
    # Prioritize matching region and genre. Unique files, no invented rankings.
    def priority(x):
        e=x[0]
        mismatch=int(bool(block.region and e.get("region")!=block.region))
        mismatch+=int(bool(block.genres and not any(norm(g) in norm(e.get("genre")) for g in block.genres)))
        if block.years:
            try:year=int(e.get("year",0))
            except (TypeError,ValueError):year=0
            mismatch+=int(not block.years[0]<=year<=block.years[1])
        return mismatch,e["id"]
    pool.sort(key=priority)
    slots=[];cursor=at
    for e,ms in pool[:count]:
        end=cursor+timedelta(milliseconds=ms)
        slots.append(dict(id=e["id"],title=e["title"],artist=e["artist"],duration_ms=ms,
                          starts_at=cursor.isoformat(),ends_at=end.isoformat(),source="local"))
        cursor=end
    return dict(schema=1,mode="local_preview",block=block.key,slots=slots,rejected=rejected,
                live_queue_changed=False,fixture=False)

def main():
    p=argparse.ArgumentParser();p.add_argument("--approvals",type=Path,required=True)
    p.add_argument("--media-root",type=Path,required=True);p.add_argument("--at",required=True)
    p.add_argument("--ffprobe",default="ffprobe");p.add_argument("--fixture",action="store_true")
    a=p.parse_args();entries=json.loads(a.approvals.read_text(encoding="utf-8-sig"))
    if not isinstance(entries,list):raise ValueError("approvals must be list")
    result=rundown(entries,a.media_root,datetime.fromisoformat(a.at),lambda f:inspect(f,a.ffprobe))
    result["fixture"]=a.fixture
    print(json.dumps(result,ensure_ascii=True,indent=2))
if __name__=="__main__":main()
