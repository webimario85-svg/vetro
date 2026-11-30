"""Mix full uncut narration with original score. Extend short visual masters if needed."""
import argparse,hashlib,importlib.util,json,math,subprocess
from pathlib import Path
spec=importlib.util.spec_from_file_location("program_sound",Path(__file__).with_name("program-sound.py"))
sound=importlib.util.module_from_spec(spec);spec.loader.exec_module(sound)
def run(args):
    r=subprocess.run(args,capture_output=True,text=True,encoding="utf-8",errors="replace")
    if r.returncode:raise RuntimeError("command failed: "+r.stderr[-1200:])
    return r.stdout
def probe(p):
    return json.loads(run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_name,codec_type,width,height,sample_rate,channels","-of","json",str(p)]))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def main():
    p=argparse.ArgumentParser();p.add_argument("--runtime",type=Path,required=True);p.add_argument("--voices",type=Path,required=True);p.add_argument("--stamp",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);results=[]
    for key in sound.CONFIG:
        voice=a.voices/(key+"-voice-v2.mp3")
        if not voice.is_file():raise FileNotFoundError(voice)
        source_duration=float(probe(voice)["format"]["duration"])
        # Never truncate the narration: 350ms lead and at least 650ms tail.
        duration=max(5,math.ceil((source_duration+1.0)*2)/2)
        bed=a.out/(key+"-bed-v3.wav");mixed=a.out/(key+"-mix-v3.wav")
        if bed.exists() or mixed.exists():raise FileExistsError(key)
        sound.write(bed,key,duration)
        filter="[0:a]volume=0.26[b];[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay=350:all=1,volume=0.9[v];[b][v]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000[a]"
        run(["ffmpeg","-hide_banner","-loglevel","error","-n","-i",str(bed),"-i",str(voice),"-filter_complex",filter,"-map","[a]","-c:a","pcm_s16le",str(mixed)])
        outdur=float(probe(mixed)["format"]["duration"])
        if outdur+0.02<source_duration+.35 or abs(outdur-duration)>.08:raise ValueError("mix duration "+key)
        run(["ffmpeg","-v","error","-i",str(mixed),"-f","null","-"])
        row={"id":key,"voice":voice.name,"voice_sha256":digest(voice),"voice_seconds":source_duration,"audio":mixed.name,"audio_sha256":digest(mixed),"duration":outdur,"voice_end_margin_seconds":round(outdur-source_duration-.35,3),"audio_decode":"PASS","approved":False}
        video=a.runtime/"renders"/("program-"+key+"-1080p-30-"+a.stamp+".mp4")
        if video.is_file():
            output=a.out/(key+"-opening-v3.mp4")
            args=["ffmpeg","-hide_banner","-loglevel","error","-n","-i",str(video),"-i",str(mixed),"-map","0:v:0","-map","1:a:0"]
            if duration==5:args+=["-c:v","copy"]
            else:args+=["-vf",f"setpts={duration/5}*PTS,fps=30,tpad=stop_mode=clone:stop_duration=0.2","-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p"]
            run(args+["-c:a","aac","-b:a","192k","-t",str(duration),"-movflags","+faststart",str(output)])
            data=probe(output)
            if abs(float(data["format"]["duration"])-duration)>.08:raise ValueError("video duration "+key)
            run(["ffmpeg","-v","error","-i",str(output),"-f","null","-"])
            row.update(video=output.name,video_sha256=digest(output),video_decode="PASS",tv_qa="pending")
        else:row["video_decode"]="not_rendered"
        results.append(row)
        print(key,source_duration,round(outdur,3),row["video_decode"],flush=True)
    (a.out/"manifest.json").write_text(json.dumps({"schema":1,"status":"candidate_not_approved","programs":results},indent=2),encoding="utf-8")
if __name__=="__main__":main()
