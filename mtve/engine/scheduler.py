"""MTVE programming core. Pure planning, no network, playback or catalog mutation."""
from dataclasses import dataclass
from datetime import datetime
from collections import Counter
import hashlib, random, re, unicodedata

@dataclass(frozen=True)
class Block:
    key: str
    name: str
    start: int
    end: int
    region: str = ""
    genres: tuple = ()
    years: tuple = ()
    rank: bool = False

BLOCKS = (
    Block("madrugada","MTVÊ Madrugada",0,6),
    Block("bom-dia","MTVÊ Bom Dia",6,9,genres=("pop","acoustic","soft rock","mpb")),
    Block("mix-brasil","Mix Brasil",9,12,region="BR"),
    Block("disk","Disk MTVÊ",12,14,rank=True),
    Block("hits","MTVÊ Hits",14,18,genres=("pop","rock","dance")),
    Block("top10","Top 10",18,19,rank=True),
    Block("flashback","Flashback",19,22,years=(1980,2009)),
    Block("volume","Volume Máximo",22,24,genres=("rock","metal","punk","alternative")),
)
def norm(s):
    return re.sub(r"[^a-z0-9]+"," ",unicodedata.normalize("NFKD",str(s or "")).encode("ascii","ignore").decode().lower()).strip()

def block_at(local):
    if local.tzinfo is None or local.utcoffset() is None:
        raise ValueError("explicit local timezone required")
    return next(b for b in BLOCKS if b.start<=local.hour<b.end)

def parse_seeds(text):
    rows=[]
    for line in text.splitlines():
        f=line.lstrip("\ufeff").split("\t")
        if len(f)!=6 or not re.fullmatch(r"[A-Za-z0-9_-]{11}",f[0]): continue
        try: year=int(f[3])
        except ValueError: year=0
        rows.append(dict(id=f[0],artist=f[1],title=f[2],year=year,director=f[4],region=f[5]))
    return rows

def eligible(catalog, allowed):
    """Only explicit editorial allowlist; candidate/official flags alone never authorize."""
    out={}
    for c in catalog:
        ident=c.get("id","")
        if (ident in allowed and ident not in out and re.fullmatch(r"[A-Za-z0-9_-]{11}",ident)
                and norm(c.get("artist")) and norm(c.get("title")) and c.get("status") not in ("blocked","rejected")):
            out[ident]=dict(c)
    return list(out.values())

def track(c):
    return (norm(c.get("artist")),norm(c.get("title")))

def fit(c,b):
    if b.region and c.get("region")!=b.region: return False
    if b.years and not b.years[0]<=int(c.get("year") or 0)<=b.years[1]: return False
    if b.genres:
        genres=norm(c.get("genre"))
        if not any(norm(g) in genres for g in b.genres): return False
    return True

def plan(catalog,allowed,local,history=(),count=10,selected_block=None):
    if not 1<=count<=40: raise ValueError("count must be 1..40")
    default=block_at(local); b=selected_block or default; pool=eligible(catalog,set(allowed))
    if not pool: raise ValueError("no eligible clips")
    seed=int.from_bytes(hashlib.sha256((local.date().isoformat()+":"+b.key).encode()).digest()[:8],"big")
    rng=random.Random(seed)
    pool.sort(key=lambda c:c["id"]);rng.shuffle(pool)
    history=list(history)[-100:]
    picked=[]; relaxations=Counter()
    for _ in range(count):
        recent=history+picked
        seen={c["id"] for c in picked}
        seen_tracks={track(c) for c in picked}
        available=[c for c in pool if c["id"] not in seen and track(c) not in seen_tracks]
        if not available: break
        last_ids={c.get("id") for c in recent[-20:]}
        last_tracks={track(c) for c in recent[-20:]}
        last_artists={norm(c.get("artist")) for c in recent[-3:]}
        previous=recent[-1].get("region") if recent else None
        def fresh(c): return c["id"] not in last_ids and track(c) not in last_tracks
        def artist_ok(c): return norm(c.get("artist")) not in last_artists
        # First prefer editorial fit, then safe fallback. Never relax authorization or duplicate in this plan.
        tiers=(("strict",lambda c:fit(c,b) and fresh(c) and artist_ok(c)),
               ("block_artist_gap",lambda c:fit(c,b) and fresh(c)),
               ("mixed_fallback",lambda c:fresh(c) and artist_ok(c)),
               ("recent_gap_relaxed",lambda c:artist_ok(c)),
               ("last_resort",lambda c:True))
        for label,pred in tiers:
            choices=[c for c in available if pred(c)]
            if choices:
                # Alternate regions outside regional blocks. No fabricated historical ranking.
                if not b.region:
                    alternate=[c for c in choices if c.get("region") in ("BR","INT") and c.get("region")!=previous]
                    if alternate: choices=alternate
                picked.append(choices[0]);relaxations[label]+=1;break
    return {"schema":1,"block":b.key,"name":b.name,"local":local.isoformat(),
            "requested":count,"clips":picked,"relaxations":dict(relaxations),
            "ranking_status":"editorial_rotation_not_historical_chart" if b.rank else None}
