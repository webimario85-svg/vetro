"""Fail closed: export only reviewed official clips, never the raw global catalog."""
import argparse,json,re,collections
from pathlib import Path
from grade_admin import atomic_write
def build(review,approvals,min_total=40,min_region=10):
    verified={r["id"]:r for r in approvals if r.get("approved") is True and r.get("actual_video_verified") is True and r.get("video_url")=="https://www.youtube.com/watch?v="+r["id"] and r.get("review_evidence")}
    rows=[];seen=set()
    for r in review["candidates"]:
        ident=r["id"]
        if ident not in verified or ident in seen or r.get("status")!="official_video_candidate" or not re.fullmatch(r"[A-Za-z0-9_-]{11}",ident):continue
        if r["video_url"]!=verified[ident]["video_url"]:continue
        seen.add(ident);rows.append(r)
    region=collections.Counter(r["region"] for r in rows)
    return {"ready":len(rows)>=min_total and all(region[k]>=min_region for k in ("BR","INT")),"approved":len(rows),"region":dict(region),"minimum":min_total,"minimum_each_region":min_region,"rows":rows}
def render_tsv(rows):
    def clean(x):return re.sub(r"[\t\r\n\x00]+"," ",str(x if x is not None else "")).strip()
    return "\n".join("\t".join(clean(r.get(k)) for k in ("id","artist","title","year","director","region")) for r in rows)+"\n"
def main():
    p=argparse.ArgumentParser();p.add_argument("--review",type=Path,required=True);p.add_argument("--approvals",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    if not a.approvals.is_file():approvals=[]
    else:approvals=json.loads(a.approvals.read_text(encoding="utf-8-sig"))
    result=build(json.loads(a.review.read_text(encoding="utf-8-sig")),approvals)
    print(json.dumps({k:v for k,v in result.items() if k!="rows"}))
    if not result["ready"]:return 2
    # Deliberately never accept an output named like the installed legacy playlist.
    if a.output.name!="mtve-editorial-approved.tsv":raise ValueError("use isolated editorial output name")
    atomic_write(a.output,render_tsv(result["rows"]))
    return 0
if __name__=="__main__":raise SystemExit(main())
