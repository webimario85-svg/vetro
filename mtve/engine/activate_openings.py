"""Activate only the nine explicitly approved and TV-tested exact assets."""
import argparse,json,re
from pathlib import Path
from grade_panel import TV
KEYS={"madrugada","bom-dia","mix-brasil","disk","hits","top10","flashback","volume","interval"}
def command(m):
    if m.get("status")!="nine_user_approved_tv_playback_pass":raise ValueError("approval status")
    rows=m["programs"]
    if len(rows)!=9 or {r["id"] for r in rows}!=KEYS:raise ValueError("coverage")
    hashes={}
    for r in rows:
        if r.get("approved") is not True or r.get("tv_qa")!="PLAY_FINISHED_PASS" or r.get("review",{}).get("decision")!="approved" or r.get("review",{}).get("reviewer")!="user" or not re.fullmatch("[A-F0-9]{64}",r.get("video_sha256","")):raise ValueError("approval evidence")
        hashes[r["id"]]=r["video_sha256"]
    c=['set -e','pkgcmd -l | grep org.vetromusic.native | grep -Fq "version [1.6.25]"',
       'test "$(app_launcher -r org.vetromusic.native 2>/dev/null || true)" = "result: not running"',
       'd=/home/owner/apps_rw/org.vetromusic.native/data','r=/opt/usr/apps/org.vetromusic.native/res/video',
       'test -f "$d/mtve-director-live"','exec 9>"$d/.mtve-opening.lock"','flock -x 9']
    for key,h in sorted(hashes.items()):
        c += [f'test "$(sha256sum "$r/mtve-review-{key}.mp4" | cut -d " " -f 1)" = "{h.lower()}"',
              f'p="$d/mtve-opening-approved-{key}"; if test -e "$p"; then test -f "$p"; test "$(cat "$p")" = "{h}"; fi']
    c+=['tmp=$(mktemp -d "$d/.opening.XXXXXX")','trap \'rm -rf "$tmp"\' EXIT']
    for key,h in sorted(hashes.items()):
        c += [f'printf "%s\\n" "{h}" > "$tmp/mtve-opening-approved-{key}"']
    c += ['chmod 644 "$tmp"/mtve-opening-approved-*','for p in "$tmp"/mtve-opening-approved-*; do mv -f "$p" "$d/"; done']
    for key,h in sorted(hashes.items()):
        c += [f'test "$(cat "$d/mtve-opening-approved-{key}")" = "{h}"']
    return "; ".join(c+['echo OPENINGS_ACTIVATED_9'])
def main():
    p=argparse.ArgumentParser();p.add_argument("--tv",required=True);p.add_argument("--manifest",type=Path,required=True);a=p.parse_args()
    m=json.loads(a.manifest.read_text(encoding="utf-8-sig"))
    out=TV(a.tv).exec(command(m))
    if out!="OPENINGS_ACTIVATED_9":raise RuntimeError("activation not confirmed")
    print(out)
if __name__=="__main__":main()
