"""Separate recording identity evidence from exact video and editorial approval."""
import argparse,json,re,sqlite3
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from scheduler import norm,parse_seeds
from grade_admin import atomic_write

ISRC=re.compile(r"^[A-Z]{2}[A-Z0-9]{3}[0-9]{7}$")
VID=re.compile(r"^[A-Za-z0-9_-]{11}$")
VARIANT=re.compile(r"\b(live|ao vivo|en vivo|remaster(?:ed|izado)?|acoustic|acustico|remix|karaoke|instrumental|demo|radio edit|cover)\b")
def isrcs(values):
    return {x for v in values or [] if isinstance(v,str) and ISRC.fullmatch(x:=v.replace("-","").upper())}
def video_id(url):
    try:
        u=urlsplit(url)
        if u.scheme not in ("http","https") or u.username or u.password:return None
        host=(u.hostname or "").lower()
        if host=="youtu.be":v=u.path.strip("/")
        elif host in ("youtube.com","www.youtube.com","m.youtube.com","music.youtube.com") and u.path=="/watch":
            vals=parse_qs(u.query).get("v",[])
            v=vals[0] if len(vals)==1 else ""
        else:return None
        return v if VID.fullmatch(v) else None
    except (TypeError,ValueError):return None
def year(value):
    if isinstance(value,int) and 1800<=value<=2100:return value
    if isinstance(value,str) and re.match(r"^\d{4}(?:-|$)",value):
        return year(int(value[:4]))
    return None
def assess(seed,review,metadata):
    # An ISRC from a matching external source may identify an audio recording, not a particular video.
    exact_source=metadata.get("id")==seed["id"]
    excluded=exact_source and (metadata.get("status")=="excluded" or metadata.get("is_live") is True)
    if not exact_source:metadata={}
    known_isrc=isrcs(metadata.get("isrcs") or ([metadata["isrc"]] if metadata.get("isrc") else []))
    expected_year=year(seed.get("year"))
    entries=[]
    for c in review.get("candidates",[]):
        if norm(c.get("artist"))!=norm(seed["artist"]) or norm(c.get("title"))!=norm(seed["title"]):continue
        links=c.get("urls") or []
        link_match=any(video_id(u)==seed["id"] for u in links)
        matched_isrc=sorted(known_isrc & isrcs(c.get("isrcs")))
        conflicting_isrc=bool(known_isrc and isrcs(c.get("isrcs")) and not matched_isrc)
        release_year=year(c.get("first_release"))
        releases=c.get("releases") or []
        release_titles=[norm(r.get("title")) for r in releases]
        variant=bool(VARIANT.search(norm(c.get("disambiguation")))) or (bool(release_titles) and all(VARIANT.search(t) for t in release_titles))
        year_delta=abs(release_year-expected_year) if release_year and expected_year else None
        # Release titles are weak clues, never proof of a different recording.
        score=100*link_match+60*bool(matched_isrc)+10*(c.get("video") in (True,"true","1"))+8*(year_delta==0)-8*variant-20*conflicting_isrc
        entries.append({"mbid":c["mbid"],"score":score,"exact_video_url":link_match,"matched_isrcs":matched_isrc,"conflicting_isrc":conflicting_isrc,"first_release_year":release_year,"year_delta":year_delta,"variant_hint":variant})
    entries.sort(key=lambda r:(-r["score"],r["mbid"]))
    linked=[r for r in entries if r["exact_video_url"] and not r["conflicting_isrc"]]
    isrc=[r for r in entries if r["matched_isrcs"]]
    if excluded:status="excluded_video"
    elif len(linked)==1:status="exact_url_candidate"
    elif len(linked)>1:status="ambiguous_url"
    elif len(isrc)==1:status="isrc_recording_candidate"
    elif not entries:status="no_match"
    else:status="review_required"
    return {"video_id":seed["id"],"source":review.get("source"),"supplemental_license":review.get("supplemental_license"),"status":status,"candidates":entries,"video_metadata_available":exact_source,"approved":False,"verified_video":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--seeds",type=Path,required=True);p.add_argument("--db",type=Path,required=True);p.add_argument("--metadata",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    seeds={s["id"]:s for s in parse_seeds(a.seeds.read_text(encoding="utf-8-sig"))}
    metadata=json.loads(a.metadata.read_text(encoding="utf-8-sig"))
    with sqlite3.connect(a.db) as db:
        reviews=[json.loads(row[0]) for row in db.execute("SELECT payload FROM reviews")]
    rows=[assess(seeds[r["video_id"]],r,metadata.get(r["video_id"],{})) for r in reviews if r["video_id"] in seeds]
    atomic_write(a.output,json.dumps({"schema":1,"reviews":rows},ensure_ascii=False,indent=2))
    from collections import Counter
    print(json.dumps({"reviews":len(rows),"statuses":dict(Counter(r["status"] for r in rows)),"video_metadata_available":sum(r["video_metadata_available"] for r in rows),"exact_url_candidates":sum(r["status"]=="exact_url_candidate" for r in rows),"approved":0}))
if __name__=="__main__":main()
