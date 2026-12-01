"""Strict editorial triage. No automatic on-air approval, no nationality exclusion."""
import argparse,collections,json,re
from pathlib import Path
from scheduler import norm,parse_seeds
from grade_admin import atomic_write
BAD=re.compile(r"\b(?:lyrics?|lyric video|letra|legendado|subtitles?|karaoke|official audio|audio only|album audio|art track|visuali[sz]er|pseudo video|static image|cover art|bootleg|fan ?(?:made|video)|reaction|react|live|ao vivo|en vivo|concert|full album|acoustic session|unplugged|making of|behind the scenes|piores clipes|performance|remix|amv|nightcore|sped up|slowed)\b")
EXPLICIT=re.compile(r"\b(?:official (?:hd |4k |full hd )?(?:music )?video|(?:music )?video oficial|clipe oficial|video clipe|videoclipe oficial|official music video|video clip)\b")
LABELS={"roadrunner records","warner music brasil","sony music brasil","universal music brasil","deck","sub pop"}
def compact(x):return norm(x).replace(" ","")
def historical(row):
    return bool(row.get("historical_evidence")) or row.get("reference_section")=="documented_airplay_claim" or row.get("mtvbrasil_reference")=="documented_airplay_claim"
def assess(seed,row,metadata,review,manual):
    # IDs are joined explicitly; a historic SONG is not proof of an exact upload.
    m=metadata if metadata.get("id")==seed["id"] else {}
    titles=[seed["title"],row.get("title"),m.get("title"),review.get("title"),manual.get("title")]
    channels=[m.get("channel"),review.get("author"),manual.get("channel")]
    if any(BAD.search(norm(t)) for t in titles if t):return "excluded_nonclip"
    if any(re.search(r"\btopic\b",norm(c)) for c in channels if c):return "excluded_art_track"
    if m.get("is_live") or m.get("was_live") or m.get("live_status") in ("is_live","was_live","is_upcoming"):return "excluded_live"
    if review.get("status") in ("excluded_title","unavailable_or_restricted") or m.get("status") in ("excluded","unavailable_or_restricted"):return "excluded_metadata"
    manual=manual if manual.get("id")==seed["id"] and compact(manual.get("artist"))==compact(seed["artist"]) and compact(manual.get("song"))==compact(seed["title"]) else {}
    if not historical(row) and manual.get("historical") is not True:return "hold_no_mtv_evidence"
    if manual.get("id")==seed["id"] and manual.get("official_channel") is True and manual.get("produced_video") is True and manual.get("url")=="https://www.youtube.com/watch?v="+seed["id"]:
        return "official_video_candidate"
    artist=compact(seed["artist"]);song=compact(seed["title"])
    for title,channel,verified in [(m.get("title"),m.get("channel"),m.get("channel_is_verified") is True),(review.get("title"),review.get("author"),False)]:
        if not title or not channel or not EXPLICIT.search(norm(title)):continue
        if not song or song not in compact(title):continue
        name=compact(channel)
        if (verified and name==artist) or (name==artist+"vevo") or (norm(channel) in LABELS and artist in compact(title)):
            return "official_video_candidate"
    return "hold_unverified_upload"
def run(seeds,catalog,meta,review,manual,playback=()):
    observations={r['id']:r for r in playback if re.fullmatch(r'[A-Za-z0-9_-]{11}',r.get('id','')) and r.get('url')=='https://www.youtube.com/watch?v='+r['id']}
    lookup={r["id"]:r for r in catalog};counts=collections.Counter();rows=[]
    seeds=list(seeds);known={s["id"] for s in seeds}
    for ident,e in manual.items():
        if ident not in known and re.fullmatch(r"[A-Za-z0-9_-]{11}",ident) and e.get("id")==ident:
            seeds.append(dict(id=ident,artist=e["artist"],title=e["song"],year=e["year"],director=e.get("director",""),region=e["region"]))
    for s in seeds:
        ident=s["id"];row=lookup.get(ident,{})
        # Missing row or mismatched catalog identity never lends provenance.
        if compact(row.get("artist"))!=compact(s["artist"]) or compact(row.get("title"))!=compact(s["title"]):row={}
        status=assess(s,row,meta.get(ident,{}),review.get(ident,{}),manual.get(ident,{}))
        observation=observations.get(ident,{})
        if observation.get('status')=='unavailable':status='excluded_playback_unavailable'
        e=manual.get(ident,{})
        if status=="official_video_candidate" and e.get("id")==ident and compact(e.get("artist"))==compact(s["artist"]) and compact(e.get("song"))==compact(s["title"]) and e.get("region") in ("BR","INT"):
            s={**s,"region":e["region"]}
        counts[status]+=1
        rows.append({**s,"status":status,"approved":False,"historical_source":(row.get("historical_evidence") or [{"url":"https://wantmymtv.org/channels/mtvbrasil/"}])[0]["url"] if historical(row) else manual.get(ident,{}).get("historical_source"),"video_url":"https://www.youtube.com/watch?v="+ident})
    return {"schema":1,"total":len(rows),"counts":dict(counts),"approved":0,"candidates":[r for r in rows if r["status"]=="official_video_candidate"],"rows":rows}
def main():
    p=argparse.ArgumentParser();p.add_argument("--playback",type=Path,default=Path(__file__).resolve().parent.parent/"assets"/"playback-observations.json");p.add_argument("--seeds",type=Path,required=True);p.add_argument("--catalog",type=Path,required=True);p.add_argument("--metadata",type=Path,required=True);p.add_argument("--review",type=Path,required=True);p.add_argument("--manual",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))
    data=run(parse_seeds(a.seeds.read_text(encoding="utf-8-sig")),load(a.catalog),load(a.metadata),load(a.review),load(a.manual),load(a.playback)["observations"])
    atomic_write(a.out,json.dumps(data,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in data.items() if k not in ("rows","candidates")}))
if __name__=="__main__":main()
