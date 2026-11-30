"""Bounded public oEmbed metadata review. No media downloading or provider bypass."""
import argparse,json,time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from grade_admin import atomic_write
from clip_editorial import historical,BAD
from scheduler import norm

def main():
    p=argparse.ArgumentParser();p.add_argument("--catalog",type=Path,required=True);p.add_argument("--review",type=Path,required=True);p.add_argument("--limit",type=int,default=12);a=p.parse_args()
    if not 1<=a.limit<=20:p.error("limit 1..20")
    rows=json.loads(a.catalog.read_text(encoding="utf-8-sig"));cache=json.loads(a.review.read_text(encoding="utf-8-sig"))
    known=set();n=0;stop=None
    eligible=[r for r in rows if historical(r) and r["id"] not in cache and not BAD.search(norm(r.get("title")))]
    # Prefer historically documented Brazilian artists and unique artists.
    eligible.sort(key=lambda r:(r.get("region")!="BR",not bool(r.get("reference_section")),not bool(r.get("year")),-(r.get("views") or 0)))
    for r in eligible:
        if n>=a.limit:break
        key=norm(r["artist"])
        if key in known:continue
        known.add(key)
        url="https://www.youtube.com/oembed?"+urlencode({"url":"https://www.youtube.com/watch?v="+r["id"],"format":"json"})
        try:
            with urlopen(Request(url,headers={"User-Agent":"MTVE private catalog review/1.0","Accept":"application/json"}),timeout=10) as response:
                raw=response.read(500001)
            if len(raw)>500000:raise ValueError("oversize")
            data=json.loads(raw);title=data.get("title","");author=data.get("author_name","")
            cache[r["id"]]={"status":"excluded_title" if BAD.search(norm(title)) else "metadata_review","title":title,"author":author,"author_url":data.get("author_url")}
        except HTTPError as exc:
            if exc.code in (403,429,503):stop="HTTP "+str(exc.code);break
            cache[r["id"]]={"status":"unavailable_or_restricted","http":exc.code}
        except (OSError,ValueError) as exc:stop=type(exc).__name__;break
        n+=1;atomic_write(a.review,json.dumps(cache,ensure_ascii=False,indent=2));time.sleep(2)
    print(json.dumps({"processed":n,"stop":stop,"cached":len(cache)}))
    return 2 if stop else 0
if __name__=="__main__":raise SystemExit(main())
