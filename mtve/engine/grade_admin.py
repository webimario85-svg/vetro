"""Local grade editor; draft only, never changes deployed player."""
import json, os, tempfile
from pathlib import Path
from scheduler import BLOCKS

def default_grade():
    return [{"key":b.key,"name":b.name,"start":b.start*60,"end":b.end*60} for b in BLOCKS]

def validate(rows):
    if not isinstance(rows,list) or not rows: raise ValueError("empty grade")
    keys={b.key for b in BLOCKS}
    cursor=0
    for r in rows:
        if not isinstance(r,dict) or set(r)!={"key","name","start","end"}: raise ValueError("fields")
        if r["key"] not in keys or not isinstance(r["name"],str) or not 1<=len(r["name"].strip())<=80: raise ValueError("program")
        if type(r["start"]) is not int or type(r["end"]) is not int or r["start"]!=cursor or not cursor<r["end"]<=1440: raise ValueError("gap or overlap")
        cursor=r["end"]
    if cursor!=1440: raise ValueError("incomplete day")
    return rows

def save(path,rows):
    validate(rows)
    path=Path(path)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".grade-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump({"schema":1,"mode":"draft","timezone":"America/Maceio","blocks":rows},f,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["default","validate","save"])
    p.add_argument("--input",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.action=="default": print(json.dumps(default_grade(),ensure_ascii=True,indent=2));return
    rows=json.loads(a.input.read_text(encoding="utf-8-sig"))
    validate(rows)
    if a.action=="save": save(a.output,rows)
    print("GRADE DRAFT PASS")
if __name__=="__main__": main()
