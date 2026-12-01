"""Replace two rejected voiceovers; keep seven approved videos byte-identical."""
import argparse,hashlib,json,math,shutil,subprocess
from pathlib import Path
def run(args):
    r=subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="replace")
    if r.returncode:raise RuntimeError(r.stderr[-1600:])
    return r.stdout
def dur(p):return float(run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(p)]))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def main():
    p=argparse.ArgumentParser()
    for k in ("source","manifest","disk","top10","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();m=json.loads(a.manifest.read_text(encoding="utf-8-sig"))
    if {r["id"] for r in m["programs"] if r["approved"]} != {"flashback","volume","mix-brasil","hits","bom-dia","madrugada","interval"}:raise ValueError("approval set mismatch")
    a.out.mkdir(parents=True,exist_ok=False)
    for r in m["programs"]:
        k=r["id"];src=a.source/r["video"];dst=a.out/r["video"]
        if sha(src)!=r["video_sha256"]:raise ValueError("original changed")
        if r["approved"]:
            shutil.copy2(src,dst)
            if sha(dst)!=r["video_sha256"]:raise ValueError("approved asset changed")
            continue
        voice=getattr(a,k);v=a.out/(k+"-voice-v4.mp3");shutil.copy2(voice,v)
        vd=dur(v);old=dur(src);duration=max(r["duration"],math.ceil((vd+1)*2)/2)
        bed=a.source/(k+"-bed-v3.wav");mix=a.out/(k+"-mix-v4.wav")
        f=f"[0:a]apad=whole_dur={duration},atrim=duration={duration},volume=0.26[b];[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay=350:all=1,volume=0.9[v];[b][v]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000[a]"
        run(["ffmpeg","-v","error","-n","-i",str(bed),"-i",str(v),"-filter_complex",f,"-map","[a]","-c:a","pcm_s16le",str(mix)])
        cmd=["ffmpeg","-v","error","-n","-i",str(src),"-i",str(mix),"-map","0:v:0","-map","1:a:0"]
        if abs(duration-old)<.06:cmd+=["-c:v","copy"]
        else:cmd+=["-vf",f"setpts={duration/old}*PTS,fps=30,tpad=stop_mode=clone:stop_duration=0.2","-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p"]
        run(cmd+["-c:a","aac","-b:a","192k","-t",str(duration),"-movflags","+faststart",str(dst)])
        run(["ffmpeg","-v","error","-i",str(dst),"-f","null","-"])
        if dur(dst)<vd+.95:raise ValueError("voice clipped")
        r.update(voice=v.name,voice_sha256=sha(v),voice_seconds=vd,audio=mix.name,audio_sha256=sha(mix),duration=dur(dst),voice_end_margin_seconds=round(dur(dst)-vd-.35,3),video_sha256=sha(dst),audio_decode="PASS",video_decode="PASS",tv_qa="pending",approved=False,review={"decision":"awaiting_recheck","note":"Revised ElevenLabs pronunciation Eme tevê; not yet approved."})
        print(k,vd,dur(dst),r["video_sha256"],flush=True)
    m["status"]="seven_approved_two_revised_pending"
    (a.out/"manifest.json").write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("REVISED_2_PRESERVED_7_PASS")
if __name__=="__main__":main()
