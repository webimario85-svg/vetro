"""Public thumbnail sample review. Never equates thumbnails with actual video inspection."""
import argparse,io,json,time
from itertools import combinations
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from PIL import Image,ImageChops,ImageStat,ImageDraw
from grade_admin import atomic_write
def compare(frames):
    if len(frames)!=3:return {"status":"incomplete"}
    scaled=[im.convert("RGB").resize((64,48)).crop((3,5,61,43)) for im in frames]
    distances=[round(sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3,2) for a,b in combinations(scaled,2)]
    if max(distances)<5 and all(max(ImageStat.Stat(im).stddev)<2 for im in scaled):return {"status":"blank_thumbnails","actual_video_verified":False}
    return {"status":"suspected_static" if max(distances)<5 else "diverse_thumbnails" if min(distances)>7 else "review_required","distance":distances,"actual_video_verified":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--review",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--limit",type=int,default=8);a=p.parse_args()
    if not 1<=a.limit<=12:p.error("limit 1..12")
    pool=json.loads(a.review.read_text(encoding="utf-8"))["candidates"]
    prior=a.out/"review.json";results=json.loads(prior.read_text(encoding="utf-8"))["rows"] if prior.exists() else []
    seen={r["id"] for r in results};candidates=[r for r in pool if r["id"] not in seen][:a.limit]
    a.out.mkdir(parents=True,exist_ok=True);stop=None
    for r in candidates:
        ident=r["id"];frames=[];urls=[]
        for n in (1,2,3):
            url=f"https://i.ytimg.com/vi/{ident}/{n}.jpg"
            try:
                with urlopen(Request(url,headers={"User-Agent":"MTVE private editorial thumbnail review/1.0"}),timeout=8) as response:raw=response.read(500001)
                if len(raw)>500000:raise ValueError("oversize thumbnail")
                im=Image.open(io.BytesIO(raw));im.load()
                if im.width<120 or im.height<90:raise ValueError("placeholder dimensions")
                frames.append(im.convert("RGB"));urls.append(url)
            except HTTPError as exc:
                if exc.code in (403,429,503):stop="HTTP "+str(exc.code)
                break
            except (OSError,ValueError) as exc:stop=type(exc).__name__;break
            time.sleep(.7)
        verdict=compare(frames)
        results.append({"id":ident,"artist":r["artist"],"title":r["title"],"urls":urls,**verdict,"approved":False})
        if frames:
            sheet=Image.new("RGB",(480,120),"#1c1c1c");draw=ImageDraw.Draw(sheet)
            draw.text((5,2),ident,fill="white")
            for i,im in enumerate(frames):sheet.paste(im.resize((150,95)),(5+158*i,20))
            sheet.save(a.out/(ident+".png"))
        atomic_write(a.out/"review.json",json.dumps({"source":"public YouTube thumbnails, not video playback","stop":stop,"rows":results},indent=2,ensure_ascii=False))
        if stop:break
    from collections import Counter
    print(json.dumps({"sampled":len(results),"statuses":dict(Counter(r["status"] for r in results)),"stop":stop}))
    return 2 if stop else 0
if __name__=="__main__":raise SystemExit(main())
