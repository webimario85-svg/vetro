"""Preview a program plan from existing local files; does not change TV."""
import argparse,json
from pathlib import Path
from datetime import datetime
from scheduler import parse_seeds,plan

def main():
    p=argparse.ArgumentParser();p.add_argument("--seeds",type=Path,required=True)
    p.add_argument("--catalog",type=Path,required=True);p.add_argument("--at",required=True)
    p.add_argument("--count",type=int,default=10);p.add_argument("--allowlist",type=Path)
    a=p.parse_args();seeds=parse_seeds(a.seeds.read_text(encoding="utf-8-sig"))
    candidates=json.loads(a.catalog.read_text(encoding="utf-8-sig"))
    enriched={r["id"]:r for r in candidates}
    rows=[{**enriched.get(r["id"],{}),**r} for r in seeds]
    allowed={r["id"] for r in seeds}
    if a.allowlist:
        approved=json.loads(a.allowlist.read_text(encoding="utf-8"))
        if not isinstance(approved,list) or not all(isinstance(x,str) for x in approved):raise ValueError("allowlist must be list of IDs")
        allowed.update(approved);rows+=candidates
    result=plan(rows,allowed,datetime.fromisoformat(a.at),count=a.count)
    print(json.dumps(result,ensure_ascii=True,indent=2))
if __name__=="__main__":main()
