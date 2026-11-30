"""Enrich existing seed IDs only, with exact normalized track/artist match."""
import argparse,collections,hashlib,json,re
from pathlib import Path
from scheduler import parse_seeds,track,norm
from grade_admin import atomic_write
GENRES={"rock","metal","punk","alternative","pop","acoustic","soft rock","mpb","dance"}
def tags(value):
    if not isinstance(value,str):return []
    # Match whole words or phrases; source tags are editorial hints, not verified facts.
    text=norm(value)
    return sorted(g for g in GENRES if re.search(r"(?<!\w)"+re.escape(g)+r"(?!\w)",text))
def enrich(seeds,catalog):
    by=collections.defaultdict(list)
    for r in catalog:
        if isinstance(r,dict) and isinstance(r.get("id"),str):by[r["id"]].append(r)
    result={}
    for seed in seeds:
        matches=[r for r in by[seed["id"]] if track(r)==track(seed) and r.get("status") not in ("blocked","rejected","excluded")]
        if len(matches)!=1:continue
        g=tags(matches[0].get("genre"))
        if g:result[seed["id"]]=g
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--seeds",type=Path,required=True);p.add_argument("--catalog",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    seeds=parse_seeds(a.seeds.read_text(encoding="utf-8-sig"));raw=a.catalog.read_bytes();catalog=json.loads(raw.decode("utf-8-sig"))
    if not isinstance(catalog,list):raise ValueError("catalog format")
    result=enrich(seeds,catalog)
    atomic_write(a.out,"MTVE-GENRES-1\n"+"".join(k+"\t"+",".join(v)+"\n" for k,v in sorted(result.items())))
    print(json.dumps({"seed_count":len(seeds),"tagged":len(result),"unknown":len(seeds)-len(result),"source_sha256":hashlib.sha256(raw).hexdigest(),"tag_counts":dict(collections.Counter(g for v in result.values() for g in v)),"provenance":"existing catalog editorial hints, not independently verified"}))
if __name__=="__main__":main()
