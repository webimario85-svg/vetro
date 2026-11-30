param([Parameter(Mandatory=$true)][string]$Video,[Parameter(Mandatory=$true)][string]$Music,[Parameter(Mandatory=$true)][string]$Voice,[Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference='Stop'
foreach($f in $Video,$Music,$Voice){if(!(Test-Path -LiteralPath $f)){throw "Missing input"}}
if(Test-Path -LiteralPath $Output){throw "Output exists"}
# Original music preserved. Voice begins on the logo reveal at 0.65s.
$filter='[1:a]aresample=48000,volume=-7dB,apad,atrim=duration=5[m];[2:a]aresample=48000,aformat=channel_layouts=stereo,volume=-2dB,adelay=650:all=1,apad,atrim=duration=5[v];[m][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.85:level=false,loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000,apad,atrim=duration=5[a]'
& ffmpeg -hide_banner -loglevel error -n -i $Video -i $Music -i $Voice -filter_complex $filter -map 0:v:0 -map '[a]' -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 -t 5 -movflags +faststart $Output
if($LASTEXITCODE){throw 'Mix failed'}
& ffprobe -v error -show_entries 'format=duration:stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_frames,sample_rate,channels' -of json $Output
if($LASTEXITCODE){throw 'Probe failed'}
& ffmpeg -v error -i $Output -f null -
if($LASTEXITCODE){throw 'Decode failed'}
Get-FileHash $Output -Algorithm SHA256
