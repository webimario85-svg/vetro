"""Join published program/award references by exact normalized song identity, never upload ID inference."""
import argparse,json,collections
from pathlib import Path
from scheduler import norm
from grade_admin import atomic_write
def key(artist,title):
    return norm(artist),norm(title)
def enrich(catalog,manifest):
    index=collections.defaultdict(list)
    for src in manifest["sources"]:
        for artist,title in src["songs"]:
            index[key(artist,title)].append({k:src[k] for k in ("url","kind","event")})
    result=[];matched=set()
    for row in catalog:
        r=dict(row);k=key(r["artist"],r["title"])
        if k in index:
            r["historical_evidence"]=index[k];matched.add(k)
        result.append(r)
    return result,{"historical_songs":len(index),"matched_songs":len(matched),"matched_uploads":sum("historical_evidence" in r for r in result),"unmatched":[list(k) for k in sorted(index.keys()-matched)]}
def main():
    p=argparse.ArgumentParser();p.add_argument("--catalog",type=Path,required=True);p.add_argument("--evidence",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    load=lambda p:json.loads(p.read_text(encoding="utf-8-sig"))
    rows,stats=enrich(load(a.catalog),load(a.evidence))
    atomic_write(a.out,json.dumps(rows,ensure_ascii=False,indent=2))
    print(json.dumps(stats,ensure_ascii=True))
if __name__=="__main__":main()
