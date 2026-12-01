param([Parameter(Mandatory=$true)][string]$NativeApp,[Parameter(Mandatory=$true)][string]$Destination,[Parameter(Mandatory=$true)][string]$Media,[Parameter(Mandatory=$true)][string]$Dotnet,[string]$ManifestPath=(Join-Path (Split-Path $PSScriptRoot -Parent) 'assets\program-v3-manifest.json'),[ValidateSet('1.6.23','1.6.24')][string]$TargetVersion='1.6.23')
$ErrorActionPreference='Stop'
$manifest=Get-Content $ManifestPath -Raw -Encoding UTF8|ConvertFrom-Json
$src=(Resolve-Path $NativeApp).Path
$dst=[IO.Path]::GetFullPath($Destination)
if($dst.StartsWith($src+'\',[StringComparison]::OrdinalIgnoreCase) -or $dst -eq $src -or (Test-Path $dst)){throw 'Isolated, new destination required'}
$version=[IO.File]::ReadAllText((Join-Path $src 'tizen-manifest.xml'))
if(!$version.Contains('version="1.6.22"')){throw 'Native version changed'}
$screen=[IO.File]::ReadAllText((Join-Path $src 'Ui\MusicPreviewScreen.cs'))
$files=[regex]'(?s)private readonly string\[\] files = \{.*?\};'
$titles=[regex]'(?s)private readonly string\[\] titles = \{.*?\};'
if($files.Matches($screen).Count -ne 1 -or $titles.Matches($screen).Count -ne 1){throw 'Preview anchors changed'}
$labels=@{'flashback'='Flashback';'volume'='Volume Maximo';'mix-brasil'='Mix Brasil';'disk'='Disk MTVE';'top10'='Top 10';'hits'='MTVE Hits';'bom-dia'='Bom Dia MTVE';'madrugada'='MTVE Madrugada';'interval'='Daqui a pouco'}
$names=@();$display=@();$expected=@{}
foreach($r in $manifest.programs){
 if(!$labels.ContainsKey($r.id) -or $r.video_decode -ne 'PASS' -or $r.video -ne ($r.id+'-opening-v3.mp4')){throw 'Unexpected preview row'}
 $f=Join-Path $Media $r.video
 if((Get-FileHash $f).Hash -ne $r.video_sha256){throw 'Preview digest mismatch'}
 $name='mtve-review-'+$r.id+'.mp4';$expected[$name]=$r.video_sha256
 $names+='"video/'+$name+'"';$display+='"'+$labels[$r.id]+' (narrada)"'
}
if($expected.Count -ne 9){throw 'Expected nine preview assets'}
$screen=$files.Replace($screen,('private readonly string[] files = { '+($names -join ', ')+' };'))
$screen=$titles.Replace($screen,('private readonly string[] titles = { '+($display -join ', ')+' };'))
# Copy only for isolated QA. Never edit the upstream worktree or install on TV.
& robocopy $src $dst /E /XD bin obj .git /XF '*.tpk' /NFL /NDL /NJH /NJS /NP
if($LASTEXITCODE -ge 8){throw 'Copy failed'}
$u=New-Object Text.UTF8Encoding($false)
[IO.File]::WriteAllText((Join-Path $dst 'Ui\MusicPreviewScreen.cs'),$screen,$u)
[IO.File]::WriteAllText((Join-Path $dst 'tizen-manifest.xml'),$version.Replace('version="1.6.22"',('version="'+$TargetVersion+'"')),$u)
foreach($r in $manifest.programs){
 $target=Join-Path $dst ('res\video\mtve-review-'+$r.id+'.mp4')
 Copy-Item (Join-Path $Media $r.video) $target
 if((Get-FileHash $target).Hash -ne $r.video_sha256){throw 'Copy digest mismatch'}
}
# Deliberately preserve current production openings; preview is manual only.
$ErrorActionPreference='Continue'
& $Dotnet build (Join-Path $dst 'OmegaTube.csproj') -c Release -v quiet -p:NuGetAudit=false -p:RestoreIgnoreFailedSources=true
if($LASTEXITCODE){throw 'Isolated Tizen build failed'}
$package=Join-Path $dst ('bin\Release\tizen60\org.vetromusic.native-'+$TargetVersion+'.tpk')
if(!(Test-Path $package)){throw 'TPK missing'}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip=[IO.Compression.ZipFile]::OpenRead($package)
try{
 foreach($name in $expected.Keys){
  $entry=$zip.GetEntry('res/video/'+$name)
  if(!$entry){throw "Missing preview $name"}
  $stream=$entry.Open()
  try{$sha=[Security.Cryptography.SHA256]::Create();try{$hash=[BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','')}finally{$sha.Dispose()}}finally{$stream.Dispose()}
  if($hash -ne $expected[$name]){throw "Package digest mismatch $name"}
 }
}finally{$zip.Dispose()}
'PREVIEW_PACKAGE_PASS '+(Get-FileHash $package).Hash
'PREVIEW_ONLY; NO INSTALL; NO APPROVAL'
