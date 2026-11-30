"""Import observed first-frame events; never promote a candidate or request playback."""
import argparse,hashlib,json,re,sqlite3
from contextlib import closing
from datetime import datetime,timezone,timedelta
from pathlib import Path
from scheduler import parse_seeds,plan,block_at,norm

LINE=re.compile(r"^\[\s*(\d+(?:\.\d+)?)\]\s+(.*)$")
LOADER=re.compile(r"^app: MTVE loader -> clip ([A-Za-z0-9_-]{11})$")
FRAME="app: MTVE first frame -> transparent"

def parse(snapshot):
    session=str(snapshot["session"])
    modified=datetime.fromtimestamp(int(snapshot["mtime"]),timezone.utc)
    end=float(snapshot["last_offset"])
    pending=None; events=[]; blocked=set()
    for line in snapshot["lines"]:
        m=LINE.match(line.strip())
        if not m: continue
        offset=float(m[1]);msg=m[2]
        if offset>end:raise ValueError("snapshot inconsistent")
        load=LOADER.fullmatch(msg)
        if load:
            pending=(load[1],offset)
        elif msg.startswith("app: MTVE bumper"):
            pending=None
        elif msg==FRAME and pending:
            ident,started=pending
            key=hashlib.sha256(f"{session}:{started:.3f}:{ident}".encode()).hexdigest()
            events.append(dict(event_id=key,clip_id=ident,offset=offset,
                played_at_estimated=(modified-timedelta(seconds=end-offset)).isoformat(),
                evidence="first_frame",session=session))
            pending=None
        elif "playability LOGIN_REQUIRED" in msg and pending:
            blocked.add(pending[0])
    return events,blocked

def save(path,events):
    with closing(sqlite3.connect(path,timeout=5)) as c,c:
        c.execute("CREATE TABLE IF NOT EXISTS observed_plays(event_id TEXT PRIMARY KEY,clip_id TEXT NOT NULL,offset REAL NOT NULL,played_at_estimated TEXT NOT NULL,evidence TEXT NOT NULL,session TEXT NOT NULL)")
        before=c.total_changes
        c.executemany("INSERT OR IGNORE INTO observed_plays VALUES(:event_id,:clip_id,:offset,:played_at_estimated,:evidence,:session)",events)
        added=c.total_changes-before
        total=c.execute("SELECT COUNT(*) FROM observed_plays").fetchone()[0]
    return added,total

def report(snapshot,catalog,seeds,db,at):
    events,blocked=parse(snapshot)
    added,total=save(db,events)
    by_id={r["id"]:r for r in catalog}
    for r in seeds:by_id[r["id"]]={**by_id.get(r["id"],{}),**r}
    allowed={r["id"] for r in seeds}
    # Observations from the legacy pool influence spacing, not candidate admission.
    with closing(sqlite3.connect(db,timeout=5)) as c:
        ids=c.execute("SELECT clip_id FROM observed_plays ORDER BY played_at_estimated DESC,offset DESC LIMIT 100").fetchall()
    history=[by_id[r[0]] for r in reversed(ids) if r[0] in by_id]
    proposed=plan(by_id.values(),allowed,at,history,count=10)
    known=sum(e["clip_id"] in by_id for e in events)
    return dict(mode="shadow_observation",first_frames=len(events),new_events=added,stored_total=total,
                matched_metadata=known,observed_in_seed_pool=sum(e["clip_id"] in allowed for e in events),
                login_required_attempts=len(blocked),provider_gate="LOGIN_REQUIRED" if blocked else None,
                timestamp_quality="estimated_from_log_mtime_and_monotonic_offset",
                planned_block=proposed["block"],planned_count=len(proposed["clips"]),
                relaxations=proposed["relaxations"],candidate_promotion=0,live_queue_changed=False)

def main():
    p=argparse.ArgumentParser()
    for key in ("snapshot","catalog","seeds","db"):p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--at",required=True);a=p.parse_args()
    snapshot=json.loads(a.snapshot.read_text(encoding="utf-8-sig"))
    catalog=json.loads(a.catalog.read_text(encoding="utf-8-sig"))
    seeds=parse_seeds(a.seeds.read_text(encoding="utf-8-sig"))
    print(json.dumps(report(snapshot,catalog,seeds,a.db,datetime.fromisoformat(a.at)),ensure_ascii=True,indent=2))
if __name__=="__main__":main()
