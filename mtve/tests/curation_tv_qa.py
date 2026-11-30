"""Opt-in TV integration QA: temporary current-block override, always restore via CAS."""
import argparse,json,re,time
from pathlib import Path
from urllib.request import Request,urlopen
p=argparse.ArgumentParser();p.add_argument("--tv",required=True);p.add_argument("--seeds",type=Path,required=True);a=p.parse_args()
base="http://127.0.0.1:18768"
def req(url,body=None,token=None):
    headers={"Content-Type":"application/json"}
    if token:headers["X-MTVE-Token"]=token
    with urlopen(Request(url,None if body is None else json.dumps(body).encode(),headers),timeout=10) as f:return f.read()
def api(path,body=None):return json.loads(req(base+path,body,token))
def tv(cmd):
    r=json.loads(req(a.tv,{"cmd":cmd}))
    if not r["ok"] or r["exit_code"]:raise RuntimeError("TV command failed")
    return r["output"]
def logs():
    return tv('grep -E "MTVE grade applied|MTVE curation|MTVE loader -> clip|MTVE first frame|MTVE director|MTVE paused" /home/owner/apps_rw/org.vetromusic.native/data/omega.log | tail -60')
def wait_for(pattern,timeout=22):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        m=re.search(pattern,logs(),re.S)
        if m:return m
        time.sleep(1)
    raise RuntimeError("runtime evidence not found")
token=req(base+"/").decode().split('const token="')[1].split('"')[0]
state=api("/api/state")
assert state["revision"]=="default" and state["draft"]==state["active"]
before=logs()
assert "MTVE curation disk fit" in before and "MTVE first frame" in before
rows=[dict(r) for r in state["active"]]
for r in rows:
    if r["key"]=="disk":r.update(key="mix-brasil",name=state["programs"]["mix-brasil"])
revision=None
try:
    revision=api("/api/publish",{"rows":rows,"expected":"default"})["revision"]
    tv("enlightenment_input_key XF86AudioNext")
    m=wait_for(r"MTVE grade applied "+revision+r".*?MTVE curation mix-brasil fit.*?MTVE loader -> clip ([A-Za-z0-9_-]{11}).*?MTVE first frame")
    ids={r.split("\t")[0]:r.split("\t")[-1] for r in a.seeds.read_text(encoding="utf-8-sig").splitlines()}
    assert ids[m.group(1)]=="BR","selected clip not BR"
    print("TV CURATION PASS: Mix Brasil selected BR clip and first frame",flush=True)
finally:
    if revision is None:
        actual=api("/api/state")["revision"]
        if actual!="default":raise RuntimeError("publish uncertain; inspect before rollback")
    else:
        restored=api("/api/restore",{"target":"default","expected":revision})
        assert restored["revision"]=="default"
        tv("enlightenment_input_key XF86AudioNext")
        wait_for(r"MTVE grade applied default.*?MTVE loader -> clip [A-Za-z0-9_-]{11}")
        assert api("/api/state")["revision"]=="default"
        print("TV RESTORE PASS: default grade restored",flush=True)
