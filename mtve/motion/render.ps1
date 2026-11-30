param(
 [string]$Runtime='E:\mtve-motion-runtime',
 [Parameter(Mandatory=$true)][string]$Logo,
 [string]$Chrome='C:\Program Files\Google\Chrome\Application\chrome.exe',
 [ValidateSet(30,60)][int]$Fps=30,
 [ValidateSet('1080p','4k')][string]$Resolution='1080p',
 [ValidateSet('draft','looks','delivery')][string]$Quality='draft'
)
$ErrorActionPreference='Stop'
$env:HYPERFRAMES_NO_TELEMETRY='1';$env:DO_NOT_TRACK='1'
$env:HYPERFRAMES_BROWSER_PATH=$Chrome
if(!(Test-Path $Chrome) -or !(Test-Path $Logo)){throw 'Missing browser or approved brand asset'}
$source=$PSScriptRoot
New-Item -ItemType Directory -Force $Runtime|Out-Null
Copy-Item "$source\package.json","$source\package-lock.json" $Runtime -Force
Push-Location $Runtime
try {
 $ErrorActionPreference='Continue'
 & npm.cmd ci --no-audit --no-fund --loglevel error
 if($LASTEXITCODE){throw 'npm ci failed'}
 $project=Join-Path $Runtime 'ident';$out=Join-Path $Runtime 'renders'
 New-Item -ItemType Directory -Force "$project\vendor","$project\assets",$out|Out-Null
 Copy-Item "$source\index.html" "$project\index.html" -Force
 Copy-Item "$Runtime\node_modules\gsap\dist\gsap.min.js" "$project\vendor\gsap.min.js" -Force
 Copy-Item $Logo "$project\assets\logo.png" -Force
 $cli="$Runtime\node_modules\.bin\hyperframes.cmd"
 Set-Location $project
 & $cli lint
 if($LASTEXITCODE){throw 'lint failed'}
 $file=Join-Path $out ("mtve-ident-{0}-{1}-{2}.mp4" -f $Resolution,$Fps,(Get-Date -Format yyyyMMdd-HHmmss))
 & $cli render --fps $Fps --resolution $Resolution --quality $Quality --workers 2 --strict --output $file
 if($LASTEXITCODE){throw 'render failed'}
 & ffprobe -v error -show_entries 'format=duration:stream=codec_name,width,height,pix_fmt,r_frame_rate' -of json $file
 if($LASTEXITCODE){throw 'probe failed'}
 Get-FileHash $file -Algorithm SHA256
}finally{Pop-Location}
