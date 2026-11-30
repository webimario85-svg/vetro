"""Draft shared-identity cards for the six remaining slots, not broadcast approval."""
import argparse,hashlib,json,os,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
CONFIG={
 "disk":("Disk MTVÊ","Os clipes que você quer ver","#ff008c","station/bumper-frame"),
 "top10":("Top 10","Os dez clipes do momento","#00e6ff","epg/background"),
 "hits":("MTVÊ Hits","Uma atrás da outra","#0088ff","station/bumper-frame"),
 "bom-dia":("Bom Dia MTVÊ","Acorda que já tem música","#00e6ff","station/bumper-frame"),
 "madrugada":("MTVÊ Madrugada","Pra quem ainda tá acordado","#0088ff","epg/background"),
 "interval":("Daqui a pouco","Mais clipes na MTVÊ","#ff008c","station/interval-frame"),
}
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def font(text,maxsize,minsize,limit,bold=True):
    path=Path(os.environ.get("WINDIR",r"C:\Windows"))/"Fonts"/("arialbd.ttf" if bold else "arial.ttf")
    for size in range(maxsize,minsize-1,-1):
        f=ImageFont.truetype(str(path),size)
        if f.getlength(text)<=limit:return f
    raise ValueError("text will not fit: "+text)
def run(args):
    r=subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="replace")
    if r.returncode:raise RuntimeError(r.stderr[-1500:])
    return r.stdout
def main():
    p=argparse.ArgumentParser();p.add_argument("--media",type=Path,required=True);p.add_argument("--logo",type=Path,required=True);p.add_argument("--audio",type=Path,required=True);p.add_argument("--intake",type=Path,required=True);a=p.parse_args()
    manifest=json.loads((a.audio/"manifest.json").read_text(encoding="utf-8"))
    assets={r["slot"]:r for r in json.loads(a.intake.read_text(encoding="utf-8-sig"))["visuals"]}
    logo=Image.open(a.logo).convert("RGBA");logo.thumbnail((230,129))
    for row in manifest["programs"]:
        key=row["id"]
        if key not in CONFIG:continue
        title,sub,accent,slot=CONFIG[key];asset=assets[slot];art=a.media/asset["relative_path"]
        if hashfile(art)!=asset["sha256"]:raise ValueError("art hash mismatch")
        bg=ImageOps.fit(Image.open(art).convert("RGB"),(1920,1080),method=Image.Resampling.LANCZOS).convert("RGBA")
        bg=Image.alpha_composite(bg,Image.new("RGBA",bg.size,(20,22,27,46)));bg.alpha_composite(logo,(1810-logo.width,74))
        layer=Image.new("RGBA",bg.size);dr=ImageDraw.Draw(layer)
        dr.polygon([(301,360),(1690,360),(1579,770),(190,770)],fill="#08090b")
        dr.polygon([(300,340),(1675,340),(1563,750),(188,750)],fill="#2d3037")
        dr.polygon([(270,316),(1010,316),(999,356),(259,356)],fill=accent)
        dr.polygon([(1018,742),(1658,742),(1649,774),(1009,774)],fill="#00e6ff")
        badge="A SEGUIR" if key=="interval" else "NO AR"
        dr.text((350,386),badge,font=font(badge,28,28,400),fill="white",anchor="lm")
        dr.text((960,505),title,font=font(title,150,64,1190),fill="white",anchor="mm")
        dr.text((960,635),sub,font=font(sub,44,28,1180,False),fill="white",anchor="mm")
        for i,h in enumerate((18,34,23,42,30)):dr.rectangle((350+i*20,727-h,361+i*20,727),fill=accent)
        background=a.audio/(key+"-art-v3.png");overlay=a.audio/(key+"-overlay-v3.png")
        bg.convert("RGB").save(background);layer.save(overlay)
        preview=Image.alpha_composite(bg,layer).convert("RGB");preview.thumbnail((960,540));preview.save(a.audio/(key+"-frame-v3.png"))
        dur=row["duration"];out=a.audio/(key+"-opening-v3.mp4");audio=a.audio/row["audio"]
        if hashfile(audio)!=row["audio_sha256"]:raise ValueError("audio changed")
        filters=f"[0:v][1:v]overlay=x='if(lt(t,0.65),-1920*pow(1-t/0.65,3),0)':y=0:eval=frame,format=yuv420p,fade=t=out:st={dur-.35}:d=0.35[v]"
        run(["ffmpeg","-hide_banner","-loglevel","error","-n","-loop","1","-framerate","30","-i",str(background),"-loop","1","-framerate","30","-i",str(overlay),"-i",str(audio),"-filter_complex_threads","2","-filter_complex",filters,"-map","[v]","-map","2:a:0","-c:v","libx264","-preset","veryfast","-threads","4","-crf","20","-c:a","aac","-b:a","192k","-t",str(dur),"-movflags","+faststart",str(out)])
        run(["ffmpeg","-v","error","-i",str(out),"-f","null","-"])
        actual=float(run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(out)]))
        if abs(actual-dur)>.08:raise ValueError("duration mismatch")
        row.update(video=out.name,video_sha256=hashfile(out),video_decode="PASS",tv_qa="pending",visual="shared_identity_draft",art_slot=slot)
        print(key,actual,"PASS",flush=True)
        tmp=a.audio/"manifest.tmp";tmp.write_text(json.dumps(manifest,indent=2),encoding="utf-8");os.replace(tmp,a.audio/"manifest.json")
if __name__=="__main__":main()
