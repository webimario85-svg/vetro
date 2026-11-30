param([string]$Runtime='E:\mtve-motion-runtime',[Parameter(Mandatory=$true)][string]$MediaRoot,[Parameter(Mandatory=$true)][string]$Logo,[string]$Chrome='C:\Program Files\Google\Chrome\Application\chrome.exe',[ValidateSet(30,60)][int]$Fps=30,[ValidateSet('1080p','4k')][string]$Resolution='1080p')
$ErrorActionPreference='Stop'
$env:HYPERFRAMES_NO_TELEMETRY='1';$env:DO_NOT_TRACK='1';$env:HYPERFRAMES_BROWSER_PATH=$Chrome
$cli=Join-Path $Runtime 'node_modules\.bin\hyperframes.cmd'
foreach($f in $cli,$Logo,$Chrome){if(!(Test-Path $f)){throw "Missing prerequisite: $f"}}
$utf8=New-Object Text.UTF8Encoding($false)
$programs=Get-Content "$PSScriptRoot\programs.json" -Raw -Encoding UTF8|ConvertFrom-Json
$manifest=Get-Content "$PSScriptRoot\..\assets\intake-manifest.json" -Raw -Encoding UTF8|ConvertFrom-Json
$template=[IO.File]::ReadAllText("$PSScriptRoot\program-template.html")
$dest=Join-Path $Runtime 'renders'
New-Item -ItemType Directory -Force $dest|Out-Null
$stamp=Get-Date -Format yyyyMMdd-HHmmss
foreach($program in $programs){
 if($program.id -notmatch '^[a-z0-9-]+$' -or $program.accent -notmatch '^#[0-9a-fA-F]{6}$'){throw 'invalid config'}
 $asset=@($manifest.visuals|Where-Object slot -eq $program.slot)
 if($asset.Count -ne 1){throw 'missing unique asset'}
 $art=Join-Path $MediaRoot $asset[0].relative_path
 if((Get-FileHash $art).Hash -ne $asset[0].sha256){throw 'art hash mismatch'}
 $project=Join-Path $Runtime ("program-"+$program.id)
 New-Item -ItemType Directory -Force "$project\vendor","$project\assets"|Out-Null
 Copy-Item "$Runtime\node_modules\gsap\dist\gsap.min.js" "$project\vendor\gsap.min.js" -Force
 Copy-Item $Logo "$project\assets\logo.png" -Force
 Copy-Item $art "$project\assets\art.png" -Force
 $html=$template.Replace('__TITLE__',[Net.WebUtility]::HtmlEncode($program.title)).Replace('__SUBTITLE__',[Net.WebUtility]::HtmlEncode($program.subtitle)).Replace('__ACCENT__',$program.accent)
 [IO.File]::WriteAllText("$project\index.html",$html,$utf8)
 $file=Join-Path $dest ("program-{0}-{1}-{2}-{3}.mp4" -f $program.id,$Resolution,$Fps,$stamp)
 Push-Location $project
 try{
  $ErrorActionPreference='Continue'
  & $cli lint
  if($LASTEXITCODE){throw 'lint failed'}
  & $cli render --fps $Fps --resolution $Resolution --quality looks --workers 2 --strict --output $file
  if($LASTEXITCODE){throw 'render failed'}
  & ffmpeg -v error -i $file -f null -
  if($LASTEXITCODE){throw 'decode failed'}
  & ffprobe -v error -show_entries 'format=duration:stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_frames' -of json $file
  if($LASTEXITCODE){throw 'probe failed'}
  Get-FileHash $file
  "PROGRAM_PASS $($program.id) $file"
 }finally{Pop-Location}
}
