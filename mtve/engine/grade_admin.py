"""Validated draft grade; export requires explicit action, never deploys."""
import json, os, tempfile, time
from pathlib import Path
from dataclasses import replace
from scheduler import BLOCKS
PROGRAMS={b.key:b for b in BLOCKS}

def default_grade():
    return [{"key":b.key,"name":b.name,"start":b.start*60,"end":b.end*60} for b in BLOCKS]

def validate(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=1440: raise ValueError("empty or excessive grade")
    cursor=0
    for r in rows:
        if not isinstance(r,dict) or set(r)!={"key","name","start","end"}: raise ValueError("fields")
        if not isinstance(r["key"],str) or r["key"] not in PROGRAMS or not isinstance(r["name"],str) or not 1<=len(r["name"].strip())<=80 or any(ord(c)<32 or ord(c)==127 for c in r["name"]): raise ValueError("program")
        if type(r["start"]) is not int or type(r["end"]) is not int or r["start"]!=cursor or not cursor<r["end"]<=1440: raise ValueError("gap or overlap")
        cursor=r["end"]
    if cursor!=1440: raise ValueError("incomplete day")
    return rows

def resolve(rows,local):
    if local.tzinfo is None or local.utcoffset() is None: raise ValueError("explicit local timezone required")
    minute=local.hour*60+local.minute
    r=next(r for r in validate(rows) if r["start"]<=minute<r["end"])
    return replace(PROGRAMS[r["key"]],name=r["name"])

def atomic_write(path,content):
    path=Path(path)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".grade-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8",newline="\n") as f:
            f.write(content);f.flush();os.fsync(f.fileno())
        # Windows readers/antivirus can briefly prevent a same-directory replace.
        # Keep the old file intact and retry only sharing/access violations.
        for attempt in range(7):
            try:
                os.replace(tmp,path)
                break
            except PermissionError as exc:
                if getattr(exc,"winerror",None) not in (5,32,33) or attempt==6:
                    raise
                time.sleep(min(.8,.05*2**attempt))
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def save(path,rows):
    validate(rows)
    atomic_write(path,json.dumps({"schema":1,"mode":"draft","timezone":"America/Maceio","blocks":rows},ensure_ascii=False,indent=2))

def load(path):
    data=json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(data,list): return validate(data)
    if not isinstance(data,dict) or data.get("schema")!=1 or data.get("mode")!="draft" or data.get("timezone")!="America/Maceio": raise ValueError("grade schema")
    return validate(data.get("blocks"))

def export(path,rows):
    validate(rows)
    atomic_write(path,"MTVE-GRADE-1\n"+"".join(f'{r["start"]}\t{r["end"]}\t{r["key"]}\n' for r in rows))

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["default","validate","save","export"])
    p.add_argument("--input",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.action=="default": print(json.dumps(default_grade(),ensure_ascii=True,indent=2));return
    if not a.input: p.error("--input required")
    if a.action in ("save","export") and not a.output: p.error("--output required")
    rows=load(a.input)
    if a.action=="save": save(a.output,rows)
    if a.action=="export": export(a.output,rows)
    print("GRADE DRAFT PASS")
if __name__=="__main__": main()
