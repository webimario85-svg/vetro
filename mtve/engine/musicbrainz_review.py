"""Noncommercial, read-only MusicBrainz metadata review; never publishes to the TV."""
import argparse,json,sqlite3,time
from pathlib import Path
from urllib.error import HTTPError
from scheduler import norm,parse_seeds

SOURCE="https://musicbrainz.org/"
LICENSE="CC-BY-NC-SA-3.0"
CONTACT="https://github.com/webimario85-svg/vetro"
def artist(r):
    return r.get("artist-credit-phrase") or "".join(
        (x.get("name") or x.get("artist",{}).get("name","")) if isinstance(x,dict) else str(x)
        for x in r.get("artist-credit",[]))
def candidate(r):
    return {"mbid":r["id"],"artist":artist(r),"title":r.get("title"),"video":r.get("video"),
            "first_release":r.get("first-release-date"),"isrcs":r.get("isrc-list",r.get("isrcs",[])),"disambiguation":r.get("disambiguation"),"urls":[rel["url"]["resource"] for rel in r.get("relations",[]) if isinstance(rel.get("url"),dict) and rel["url"].get("resource")],"tags":[{"name":t.get("name"),"count":t.get("count")} for t in r.get("tag-list",r.get("tags",[])) if t.get("name")],
            "releases":[{"mbid":x.get("id"),"title":x.get("title"),"date":x.get("date")} for x in r.get("release-list",r.get("releases",[]))[:10]]}
def match(seed,records):
    matches=[candidate(r) for r in records if r.get("id") and norm(artist(r))==norm(seed["artist"]) and norm(r.get("title"))==norm(seed["title"])]
    unique={r["mbid"]:r for r in matches}
    return {"source":SOURCE,"supplemental_license":LICENSE,"video_id":seed["id"],"seed_artist":seed["artist"],"seed_title":seed["title"],
            "status":"review_unique_recording" if len(unique)==1 else "review_ambiguous" if unique else "no_exact_match",
            "candidates":list(unique.values()),"verified_video":False,"approved":False}
def run(seeds,db,client,limit=5):
    db.execute("CREATE TABLE IF NOT EXISTS reviews (video_id TEXT PRIMARY KEY, identity TEXT NOT NULL, reviewed INTEGER NOT NULL, payload TEXT NOT NULL)")
    counts={"queried":0,"cached":0,"review_unique_recording":0,"review_ambiguous":0,"no_exact_match":0,"with_tags":0}
    seen=set()
    for s in seeds:
        ident=s["id"]
        if ident in seen:continue
        seen.add(ident)
        key=json.dumps([norm(s["artist"]),norm(s["title"])])
        row=db.execute("SELECT identity,reviewed,payload FROM reviews WHERE video_id=?",(ident,)).fetchone()
        if row and row[0]==key and time.time()-row[1]<30*86400:
            counts["cached"]+=1
            continue
        if counts["queried"]>=limit:break
        try:
            result=client.search_recordings(artist=s["artist"],recording=s["title"],limit=25,strict=True)
            review=match(s,result.get("recording-list",result.get("recordings",[])))
        except Exception as exc:
            # Stop on any provider error; never retry automatically or rotate IPs.
            counts["stopped"]=type(exc).__name__
            if isinstance(exc,HTTPError):counts["http_status"]=exc.code;counts["retry_after"]=exc.headers.get("Retry-After")
            break
        db.execute("INSERT OR REPLACE INTO reviews VALUES(?,?,?,?)",(ident,key,int(time.time()),json.dumps(review,ensure_ascii=False)))
        db.commit()
        counts["queried"]+=1
        counts[review["status"]]+=1
        counts["with_tags"]+=int(any(r["tags"] for r in review["candidates"]))
    return counts
class SingleRequestClient:
    """Use the documented JSON API with bounded one-shot HTTP transport."""
    def __init__(self):self.last=0.0
    def search_recordings(self,*,artist,recording,limit,strict):
        from urllib.parse import urlencode
        from urllib.request import Request,urlopen

        def quote(s):return '"'+s.replace('\\','\\\\').replace('"','\\"')+'"'
        query='artist:'+quote(artist)+' AND recording:'+quote(recording)
        time.sleep(max(0,1.5-(time.monotonic()-self.last)))
        self.last=time.monotonic()
        url='https://musicbrainz.org/ws/2/recording?'+urlencode({'query':query,'limit':limit,'fmt':'json'})
        with urlopen(Request(url,headers={'User-Agent':'MTVE-Catalog-Review/0.1 ('+CONTACT+')'}),timeout=12) as response:
            payload=response.read(4_000_001)
        if len(payload)>4_000_000:raise ValueError('response limit')
        return json.loads(payload)

def main():
    p=argparse.ArgumentParser();p.add_argument("--seeds",type=Path,required=True);p.add_argument("--db",type=Path,required=True);p.add_argument("--limit",type=int,default=5);a=p.parse_args()
    if not 1<=a.limit<=25:p.error("limit must be 1..25 per manual batch")
    mb=SingleRequestClient()
    seeds=parse_seeds(a.seeds.read_text(encoding="utf-8-sig"))
    with sqlite3.connect(a.db,timeout=5) as db:result=run(seeds,db,mb,a.limit)
    print(json.dumps(result,ensure_ascii=False))
    if "stopped" in result:raise SystemExit(2)
if __name__=="__main__":main()
