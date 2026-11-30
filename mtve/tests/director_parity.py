"""Generate deterministic Python reference trace, then compare native C# results."""
from datetime import datetime,timezone,timedelta
from pathlib import Path
import random,sys
from director import Director
from grade_admin import default_grade,export

def generate(root):
    root=Path(root);grade=default_grade();grade[1]["end"]=550;grade[2]["start"]=550
    export(root/"grade.tsv",grade)
    rng=random.Random(137);d=Director(grade);now=0;minute=538;instance=0;position=0
    lines=[]
    for i in range(1000):
        now+=rng.randint(100,30000);boundary=i%11==0
        if boundary: instance+=1;position=0;minute=(minute+rng.randint(0,190))%1440
        else: position+=rng.randint(500,10000)
        remaining=max(0,90000-position);playing=i%7!=0
        transition=i%17==0;bumper=i%23==0;upcoming=i%3!=0;weather=i%4!=0;ranking=i%5!=0
        approved=[x for x in ("credits","up-next","weather","countdown","program:disk","program:flashback","program:mix-brasil") if rng.random()>.2]
        clip="same" if instance%2 else "other"
        local=datetime(2026,11,30,minute//60,minute%60,tzinfo=timezone(timedelta(hours=-3)))
        result=d.step(local=local,now=now,clip=clip,instance=instance,position=position,remaining=remaining,playing=playing,transition=transition,bumper=bumper,boundary=boundary,upcoming=upcoming,weather=weather,ranking_verified=ranking,approved=approved)
        expected="|".join(result[k] or "none" for k in ("block","next_block","insertion","overlay","action"))
        row=[minute,now,clip,instance,position,remaining,*map(int,(playing,transition,bumper,boundary,upcoming,weather,ranking)),",".join(approved),expected]
        lines.append("\t".join(map(str,row)))
    (root/"trace.tsv").write_text("\n".join(lines)+"\n",encoding="utf-8")
if __name__=="__main__":generate(sys.argv[1])
