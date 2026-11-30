"""One bounded MusicBrainz URL lookup batch, separate from editorial approval."""
import argparse,json,re,time,sqlite3
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from recording_identity import video_id
from scheduler import parse_seeds,norm
from grade_admin import atomic_write
from musicbrainz_review import CONTACT

def resources(seeds):
    return ["https://www.youtube.com/watch?v="+r["id"] for r in seeds]

def assess(seeds,payload):
    index={s["id"]:s for s in seeds}
    out={ident:[] for ident in index}
    for row in payload.get("urls",[]):
        resource=row.get("resource")
        ident=video_id(resource)
        if ident not in index:continue
        s=index[ident]
        for rel in row.get("relations",[]):
            rec=rel.get("recording")
            if not isinstance(rec,dict) or not rec.get("id"):continue
            credits=rec.get("artist-credit") or []
            artist="".join((a.get("name") or a.get("artist",{}).get("name",""))+a.get("joinphrase","") for a in credits if isinstance(a,dict))
            title=rec.get("title")
            agrees=bool(artist and title and norm(artist)==norm(s["artist"]) and norm(title)==norm(s["title"]))
            out[ident].append(dict(mbid=rec["id"],resource=resource,relationship=rel.get("type"),artist=artist,title=title,identity_agrees=agrees))
    return [{"video_id":ident,"candidates":c,"status":"url_relationship_candidate" if len({r["mbid"] for r in c})==1 and any(r["identity_agrees"] for r in c) else "review_required" if c else "no_url_match","approved":False,"verified_video":False} for ident,c in out.items()]

def reconcile(rows,cached):
    for r in rows:
        prior=cached.get(r["video_id"],{})
        for c in r["candidates"]:
            matches=[x for x in prior.get("candidates",[]) if x.get("mbid")==c["mbid"] and norm(x.get("artist"))==norm(prior.get("seed_artist")) and norm(x.get("title"))==norm(prior.get("seed_title")) and norm(c.get("title"))==norm(x.get("title"))]
            if len(matches)==1 and not c.get("artist"):
                c["artist"]=matches[0]["artist"];c["identity_agrees"]=True;c["identity_source"]="cached_exact_mbid"
        distinct={c["mbid"] for c in r["candidates"]}
        if len(distinct)==1 and any(c["identity_agrees"] for c in r["candidates"]):r["status"]="url_relationship_candidate"
        elif distinct:r["status"]="review_required"
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument("--seeds",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--limit",type=int,default=5);p.add_argument("--cache",type=Path);p.add_argument("--offline",action="store_true");a=p.parse_args()
    if not 2<=a.limit<=25:p.error("limit 2..25")
    seeds=parse_seeds(a.seeds.read_text(encoding="utf-8-sig"))[:a.limit]
    if a.offline:
        if not a.cache:p.error("offline requires --cache")
        result=json.loads(a.output.read_text(encoding="utf-8"))
        with sqlite3.connect(a.cache) as db:cached={x["video_id"]:x for (raw,) in db.execute("SELECT payload FROM reviews") for x in [json.loads(raw)]}
        reconcile(result["reviews"],cached)
        atomic_write(a.output,json.dumps(result,ensure_ascii=False,indent=2))
        print(json.dumps({"offline":True,"reviews":len(result["reviews"]),"identity_agrees":sum(r["status"]=="url_relationship_candidate" for r in result["reviews"]),"approved":0}));return 0
    url="https://musicbrainz.org/ws/2/url?"+urlencode([("resource",u) for u in resources(seeds)]+[("inc","recording-rels"),("fmt","json")])
    try:
        with urlopen(Request(url,headers={"User-Agent":"MTVE-Catalog-Review/0.1 ("+CONTACT+")"}),timeout=12) as r:raw=r.read(2_000_001)
        if len(raw)>2_000_000:raise ValueError("response too large")
        rows=assess(seeds,json.loads(raw))
    except HTTPError as exc:
        print(json.dumps({"status":"stopped","http_status":exc.code,"retry_after":exc.headers.get("Retry-After")}));return 2
    except (OSError,ValueError) as exc:
        print(json.dumps({"status":"stopped","error":type(exc).__name__}));return 2
    result={"source":"https://musicbrainz.org/","queried":len(seeds),"reviews":rows,"approved":0}
    atomic_write(a.output,json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({"queried":len(seeds),"with_relationships":sum(bool(r["candidates"]) for r in rows),"identity_agrees":sum(r["status"]=="url_relationship_candidate" for r in rows),"approved":0}))
    return 0
if __name__=="__main__":raise SystemExit(main())
