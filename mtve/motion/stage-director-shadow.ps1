param([Parameter(Mandatory=$true)][string]$Root,[Parameter(Mandatory=$true)][string]$Python,[Parameter(Mandatory=$true)][string]$Dotnet,[Parameter(Mandatory=$true)][string]$FullHdIdent)
$ErrorActionPreference='Stop'
$a=Join-Path $Root 'app\OmegaTube'
$m=Join-Path $a 'Ui\MusicScreen.cs'
$c=Join-Path $a 'Ui\MusicDirectorShadow.cs'
$g=Join-Path $a 'res\mtve-grade.tsv'
$v=Join-Path $a 'tizen-manifest.xml'
$preview=Join-Path $a 'Ui\MusicPreviewScreen.cs'
$ident=Join-Path $a 'res\video\mtve-qa-ident.mp4'
if((Get-FileHash $FullHdIdent).Hash -ne '52C4E34324AB05A8A27D2B1EF52761F0F02D57CF572CD06C6B247D493F0F4675' -or (Get-FileHash $ident).Hash -ne 'B361E1AD085E105497C34DB486B237645587FEFEDCF12573FABF20C04B53603C'){throw 'Ident hash mismatch'}
$backup=Join-Path (Split-Path $Root -Parent) 'mtve-before-audit-director'
if((Test-Path $backup) -or (Test-Path $g)){throw 'Backup or grade already exists'}
$s=[IO.File]::ReadAllText($m).Replace("`r`n","`n")
$manifest=[IO.File]::ReadAllText($v)
if(([regex]::Matches($manifest,'version="1\.6\.18"')).Count -ne 1){throw 'Version mismatch'}
function ReplaceOnce($old,$new) {
 if(([regex]::Matches($script:s,[regex]::Escape($old))).Count -ne 1){throw "Anchor mismatch: $old"}
 $script:s=$script:s.Replace($old,$new)
}
ReplaceOnce 'private readonly MusicDirectorShadow directorShadow = new MusicDirectorShadow();' 'private MusicDirectorShadow directorShadow;'
ReplaceOnce "public MusicScreen(App app) : base(app)`n        {" @'
public MusicScreen(App app) : base(app)
        {
            try { directorShadow = new MusicDirectorShadow(Asset("mtve-grade.tsv")); }
            catch (Exception ex) { NativeCore.Log("MTVE director disabled: "+ex.GetType().Name); }
'@
ReplaceOnce '            directorShadow.Observe(clips[index].Id, stats.PositionMs, stats.DurationMs-stats.PositionMs, playing, covered, index+1<clips.Length);' '            ObserveDirector(stats.PositionMs, stats.DurationMs-stats.PositionMs, playing, covered, false);'
ReplaceOnce "        private void Next(bool naturalEnd = false)`n        {" @'
        private void ObserveDirector(long pos,long remaining,bool playing,bool covered,bool boundary)
        {
            try { directorShadow?.Observe(clips[index].Id,generation,pos,remaining,playing,covered,boundary,msg=>NativeCore.Log(msg)); }
            catch (Exception ex) { directorShadow=null; NativeCore.Log("MTVE director disabled: "+ex.GetType().Name); }
        }
        private void Next(bool naturalEnd = false)
        {
            ObserveDirector(position,0,false,false,true);
'@
ReplaceOnce '            NativeCore.Log("MTVE loader -> clip " + clip.Id);' "            ObserveDirector(0,0,false,true,false);`n            NativeCore.Log(`"MTVE loader -> clip `" + clip.Id);"
ReplaceOnce 'new MusicPreviewScreen(App)' 'new MusicPreviewScreen(App,()=>serial)'
$engine=Join-Path $PSScriptRoot '..\engine'
$oldEnv=$env:PYTHONPATH;$env:PYTHONPATH=$engine
$tmp=[IO.Path]::GetTempFileName()
try {
 & $Python -c "import sys; from grade_admin import export,default_grade; export(sys.argv[1],default_grade())" $tmp
 if($LASTEXITCODE){throw 'Grade export failed'}
 New-Item -ItemType Directory $backup|Out-Null
 Copy-Item $m,$c,$v,$preview,$ident $backup
 Copy-Item (Join-Path $PSScriptRoot 'MusicPreviewScreen1619.cs') $preview
 Copy-Item $FullHdIdent $ident
 Copy-Item $tmp $g
 Copy-Item (Join-Path $PSScriptRoot 'MusicDirectorShadow.cs') $c
 $u=New-Object Text.UTF8Encoding($false)
 [IO.File]::WriteAllText($m,$s,$u)
 [IO.File]::WriteAllText($v,$manifest.Replace('version="1.6.18"','version="1.6.19"'),$u)
} finally {Remove-Item $tmp -ErrorAction SilentlyContinue;$env:PYTHONPATH=$oldEnv}
$ErrorActionPreference='Continue'
& $Dotnet build "$a\OmegaTube.csproj" -c Release --no-restore -v quiet
if($LASTEXITCODE){throw 'Build failed'}
'BUILD_1619_PASS'
