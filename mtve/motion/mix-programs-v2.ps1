param([Parameter(Mandatory=$true)][string]$Runtime,[Parameter(Mandatory=$true)][string]$Stamp,[Parameter(Mandatory=$true)][string]$FlashVoice)
$ErrorActionPreference='Stop'
$dest=Join-Path $Runtime 'renders'
$audio=Join-Path $Runtime 'audio-v2'
if(!(Test-Path $FlashVoice)){throw 'Missing flashback voice'}
foreach($id in 'flashback','volume','mix-brasil'){
 $video=Join-Path $dest "program-$id-1080p-30-$Stamp.mp4"
 $bed=Join-Path $audio "$id-bed-v1.wav"
 $out=Join-Path $dest "program-$id-v2-mix-$Stamp.mp4"
 if(!(Test-Path $video) -or !(Test-Path $bed) -or (Test-Path $out)){throw "Input/output conflict $id"}
 $ErrorActionPreference='Continue'
 if($id -eq 'flashback'){
  & ffmpeg -hide_banner -loglevel error -n -i $video -i $bed -i $FlashVoice -filter_complex '[1:a]volume=0.30[b];[2:a]aresample=48000,aformat=channel_layouts=stereo,adelay=600:all=1,volume=0.85[v];[b][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000[a]' -map 0:v:0 -map '[a]' -c:v copy -c:a aac -b:a 192k -t 5 -movflags +faststart $out
 }else{
  & ffmpeg -hide_banner -loglevel error -n -i $video -i $bed -map 0:v:0 -map 1:a:0 -af 'loudnorm=I=-16:TP=-2:LRA=7,aresample=48000' -c:v copy -c:a aac -b:a 192k -t 5 -movflags +faststart $out
 }
 if($LASTEXITCODE){throw 'mix failed'}
 & ffmpeg -v error -i $out -f null -
 if($LASTEXITCODE){throw 'decode failed'}
 & ffprobe -v error -show_entries 'format=duration:stream=codec_name,width,height,sample_rate,channels' -of compact $out
 if($LASTEXITCODE){throw 'probe failed'}
 & ffmpeg -hide_banner -nostats -i $out -vn -af 'ebur128=peak=true' -f null - 2>&1 | Select-Object -Last 13
 $hash=(Get-FileHash $out).Hash
 "MIX_PASS $id $hash"
 & ffmpeg -v error -n -ss 2 -i $out -frames:v 1 -vf 'scale=960:540' (Join-Path $audio "$id-frame-v2.png")
}
