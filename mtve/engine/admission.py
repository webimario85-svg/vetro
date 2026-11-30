"""Fail-closed admission for a future live queue. Shadow observations are not approvals."""
import argparse,hashlib,json,re
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import Counter

BASIS={"original","licensed","public_domain","provider_authorized"}
PROVIDERS={"local","youtube_embed"}
ID=re.compile(r"^[A-Za-z0-9_-]{1,80}$")
MAX_AGE=timedelta(days=7)

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def validate(entry,root,now,provider_health):
    if not isinstance(entry,dict):return "invalid_entry"
    ident=entry.get("id")
    if not isinstance(ident,str) or not ID.fullmatch(ident):return "invalid_id"
    if entry.get("approved") is not True:return "not_approved"
    if entry.get("rights_basis") not in BASIS or not str(entry.get("rights_evidence") or "").strip():return "rights_missing"
    if not str(entry.get("artist") or "").strip() or not str(entry.get("title") or "").strip():return "metadata_missing"
    provider=entry.get("provider")
    if provider not in PROVIDERS:return "unsupported_provider"
    if provider=="local":
        if entry["rights_basis"]=="provider_authorized":return "local_rights_missing"
        try:
            rel=Path(entry["file"])
            if rel.is_absolute() or ".." in rel.parts:return "unsafe_path"
            path=(root/rel).resolve()
            if not path.is_relative_to(root.resolve()):return "unsafe_path"
            if path.suffix.lower() not in (".mp4",".webm"):return "unsupported_media"
            if not path.is_file():return "file_missing"
            if digest(path)!=entry.get("sha256"):return "hash_mismatch"
        except (KeyError,TypeError,OSError,ValueError):return "file_invalid"
    else:
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}",ident):return "invalid_youtube_id"
        if provider_health.get(provider)!="verified":return "provider_unavailable"
        if entry.get("embed_allowed") is not True:return "embed_not_verified"
        try:
            checked=datetime.fromisoformat(entry["verified_at"])
            if checked.utcoffset() is None or not timedelta(0)<=now-checked<=MAX_AGE:return "verification_stale"
        except (KeyError,TypeError,ValueError):return "verification_stale"
    return "eligible"

def evaluate(entries,root,now,provider_health,min_pool=10):
    if now.utcoffset() is None:raise ValueError("timezone required")
    if min_pool<1:raise ValueError("minimum pool must be positive")
    counts=Counter();eligible=[];seen=set()
    for entry in entries:
        result=validate(entry,root,now,provider_health)
        if result=="eligible":
            if entry["id"] in seen:result="duplicate"
            else:seen.add(entry["id"]);eligible.append(entry["id"])
        counts[result]+=1
    return {"mode":"preflight","ready":len(eligible)>=min_pool,"eligible_count":len(eligible),
            "required_pool":min_pool,"reasons":dict(counts),"eligible_ids":eligible,
            "live_queue_changed":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--approvals",type=Path,required=True);p.add_argument("--media-root",type=Path,required=True)
    p.add_argument("--observation",type=Path,required=True);p.add_argument("--min-pool",type=int,default=10)
    a=p.parse_args()
    entries=json.loads(a.approvals.read_text(encoding="utf-8-sig"))
    observation=json.loads(a.observation.read_text(encoding="utf-8-sig"))
    if not isinstance(entries,list):raise ValueError("approvals must be list")
    # Absence of LOGIN_REQUIRED is not proof of a healthy supported embed.
    status="blocked" if observation.get("provider_gate") else "unverified"
    result=evaluate(entries,a.media_root,datetime.now(timezone.utc),{"youtube_embed":status},a.min_pool)
    result["provider_status"]=status
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
