"""Original five-second program stings, no samples. Candidate audio, not approved."""
import math,random,wave,struct,argparse
from pathlib import Path
RATE=48000
TAU=math.tau
CONFIG={
 "flashback":(112,48,[0,7,12,10,7,3,7,12],"retro"),
 "volume":(144,40,[0,0,7,3,0,10,7,3],"drive"),
 "mix-brasil":(120,45,[0,7,10,12,5,9,7,3],"bright"),
}
CONFIG.update({
 "disk":(132,43,[0,7,3,10,0,12,7,5],"bright"),
 "top10":(138,46,[0,3,7,10,12,15,19,12],"drive"),
 "hits":(128,48,[0,7,12,9,5,7,10,12],"bright"),
 "bom-dia":(106,50,[0,4,7,9,5,9,12,7],"bright"),
 "madrugada":(80,45,[0,3,7,10,5,7,12,10],"retro"),
 "interval":(124,47,[0,7,10,12,3,7,12,0],"bright"),
})
def write(path,key,duration=5):
 bpm,root,notes,style=CONFIG[key];beat=60/bpm
 rng=random.Random(193+root);length=round(duration*RATE)
 left=[0.0]*length;right=[0.0]*length
 def add(start,dur,pan,fn):
  a=int(start*RATE);count=min(int(dur*RATE),length-a)
  for i in range(max(0,count)):
   t=i/RATE;v=fn(t);left[a+i]+=v*math.sqrt((1-pan)/2);right[a+i]+=v*math.sqrt((1+pan)/2)
 def env(t,d,a=.012,r=.075):return min(1,t/a,max(0,(d-t)/r))
 def tone(start,dur,n,amp,pan,kind):
  f=440*2**((n-69)/12)
  def fn(t):
   phase=TAU*f*t
   if kind=="drive":s=math.tanh(2.8*(math.sin(phase)+.25*math.sin(3*phase)))
   elif kind=="retro":s=math.sin(phase)+.26*math.sin(2*phase)+.13*math.sin(3*phase)
   else:s=math.sin(phase)+.24*math.sin(2*phase)*math.exp(-5*t)+.14*math.sin(4*phase)*math.exp(-12*t)
   return amp*env(t,dur)*s
  add(start,dur,pan,fn)
 # Beat grid, bass, syncopated upper stabs, electronic percussion.
 for i in range(math.ceil(duration*2/beat)):
  start=.1+i*beat/2
  if start>=duration-.95:break
  if i%2==0:add(start,.18,0,lambda t:.35*math.exp(-22*t)*math.sin(TAU*(48*t+4*(1-math.exp(-30*t)))))
  if i%4==2:add(start,.12,.12,lambda t:.14*math.exp(-32*t)*(rng.uniform(-1,1)*.8+math.sin(TAU*175*t)*.2))
  add(start+.018,.055,-.25 if i%2 else .25,lambda t:.075*math.exp(-75*t)*rng.uniform(-1,1))
  tone(start,min(.20,beat*.42),root+notes[i%len(notes)],.19,0,style)
  if i%4 in (1,3):
   for k,n in enumerate((root+24+notes[i%len(notes)],root+31+notes[i%len(notes)])):
    tone(start+.03,.16,n,.065,(-.45,.45)[k],style)
 # Rise synchronized with the graphic wipe; resolved chord and short fade.
 add(duration-1.15,.45,0,lambda t:.065*env(t,.45,.12,.09)*rng.uniform(-1,1)*(.5+t))
 for k,n in enumerate((root,root+12,root+19,root+24)):
  tone(duration-.81,.66,n,.10,(-.4,-.15,.15,.4)[k],style)
 peak=max(max(map(abs,left)),max(map(abs,right)),.001)
 gain=min(1,.70/peak);pcm=bytearray()
 for i in range(length):
  fade=min(1,(length-1-i)/(RATE*.04))
  pcm.extend(struct.pack("<hh",int(left[i]*gain*fade*32767),int(right[i]*gain*fade*32767)))
 with wave.open(str(path),"wb") as w:w.setparams((2,2,RATE,length,"NONE","not compressed"));w.writeframes(pcm)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 for k in CONFIG:write(a.out/(k+"-bed-v1.wav"),k)
 print("Original beds + embedded transition FX, 5s stereo")
