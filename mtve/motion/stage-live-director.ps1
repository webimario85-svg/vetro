param([Parameter(Mandatory=$true)][string]$Root,[Parameter(Mandatory=$true)][string]$Dotnet)
$ErrorActionPreference='Stop'
$a=Join-Path $Root 'app\OmegaTube'
$m=Join-Path $a 'Ui\MusicScreen.cs'
$c=Join-Path $a 'Ui\MusicDirectorShadow.cs'
$q=Join-Path $a 'Ui\MusicLiveQueue.cs'
$v=Join-Path $a 'tizen-manifest.xml'
$old=Join-Path $a 'bin\Release\tizen60\org.vetromusic.native-1.6.19.tpk'
$backup=Join-Path (Split-Path $Root -Parent) 'mtve-before-live-director'
if((Test-Path $backup) -or (Test-Path $q)){throw 'Backup or source collision'}
if((Get-FileHash $old).Hash -ne '85AC2E9B654BB3AD68D96503C69EE35A060AEAAFD27DCAD42AD9056E92B257D1'){throw '1.6.19 package changed'}
$s=[IO.File]::ReadAllText($m).Replace("`r`n","`n")
$director=[IO.File]::ReadAllText($c).Replace("`r`n","`n")
$manifest=[IO.File]::ReadAllText($v)
if(!$manifest.Contains('version="1.6.19"')){throw 'version mismatch'}
function ReplaceOnce($old,$new){
 if(([regex]::Matches($script:s,[regex]::Escape($old))).Count -ne 1){throw "Anchor mismatch: $old"}
 $script:s=$script:s.Replace($old,$new)
}
ReplaceOnce 'private MusicDirectorShadow directorShadow;' @'
private MusicDirectorShadow directorShadow;
        private bool liveDirector;
        private string queueBlock;
'@
ReplaceOnce '            introPlayed = false;' @'
            liveDirector = directorShadow != null && System.IO.File.Exists(System.IO.Path.Combine(Tizen.Applications.Application.Current.DirectoryInfo.Data,"mtve-director-live"));
            if(liveDirector) {
                ObserveDirector(0,0,false,false,true);
                ReorderForProgram(null);
            }
            introPlayed = false;
'@
ReplaceOnce @'
        private void ObserveDirector(long pos,long remaining,bool playing,bool covered,bool boundary)
        {
            try { directorShadow?.Observe(clips[index].Id,generation,pos,remaining,playing,covered,boundary,msg=>NativeCore.Log(msg)); }
            catch (Exception ex) { directorShadow=null; NativeCore.Log("MTVE director disabled: "+ex.GetType().Name); }
        }
'@ @'
        private string ObserveDirector(long pos,long remaining,bool playing,bool covered,bool boundary)
        {
            try { return directorShadow?.Observe(clips[index].Id,generation,pos,remaining,playing,covered,boundary,msg=>NativeCore.Log(msg)); }
            catch (Exception ex) { directorShadow=null; liveDirector=false; NativeCore.Log("MTVE director disabled: "+ex.GetType().Name); return null; }
        }
        private void ReorderForProgram(string previous)
        {
            if(!liveDirector || directorShadow==null) return;
            try {
                queueBlock=directorShadow.ActiveBlock;
                MusicLiveQueue.Prioritize(clips,index,queueBlock,previous);
                NativeCore.Log("MTVE live queue program="+queueBlock+" remaining="+(clips.Length-index));
            } catch(Exception ex) {liveDirector=false; NativeCore.Log("MTVE live queue disabled: "+ex.GetType().Name);}
        }
'@
ReplaceOnce @'
            ObserveDirector(position,0,false,false,true);
            AdvanceIndex();
'@ @'
            string previous=clips[index].Id;
            ObserveDirector(position,0,false,false,true);
            AdvanceIndex();
            if(liveDirector && (index==0 || queueBlock!=directorShadow.ActiveBlock)) ReorderForProgram(previous);
'@
ReplaceOnce @'
            if (playing)
            {
                if (creditsStarted < 0) creditsStarted = stats.PositionMs;
                if (stats.PositionMs - creditsStarted < 10000) ShowCredits(1);
                else if (stats.DurationMs > 15000 && stats.PositionMs >= stats.DurationMs - 6000) ShowCredits(2);
                else HideCredits();
            }
            else HideCredits();
            ObserveDirector(stats.PositionMs, stats.DurationMs-stats.PositionMs, playing, covered, false);
'@ @'
            string decision=ObserveDirector(stats.PositionMs,stats.DurationMs-stats.PositionMs,playing,covered,false);
            if (playing && !covered)
            {
                if (creditsStarted < 0) creditsStarted = stats.PositionMs;
                if (liveDirector && decision!=null) {
                    if(decision.Split('|')[3]=="credits") ShowCredits(1);
                    else if(stats.DurationMs>15000 && stats.PositionMs>=stats.DurationMs-6000) ShowCredits(2);
                    else HideCredits();
                } else if (stats.PositionMs - creditsStarted < 10000) ShowCredits(1);
                else if (stats.DurationMs > 15000 && stats.PositionMs >= stats.DurationMs - 6000) ShowCredits(2);
                else HideCredits();
            }
            else HideCredits();
'@
if(!$director.Contains('internal void Observe(') -or !$director.Contains('if(state!=last) {log("MTVE director shadow "+state);last=state;}')){throw 'Director mismatch'}
$director=$director.Replace('internal void Observe(', "internal string ActiveBlock => block;`n    internal string Observe(").Replace('if(state!=last) {log("MTVE director shadow "+state);last=state;}','if(state!=last) {log("MTVE director shadow "+state);last=state;}'+[char]10+'        return state;')
New-Item -ItemType Directory $backup|Out-Null
Copy-Item $m,$c,$v,$old $backup
$u=New-Object Text.UTF8Encoding($false)
[IO.File]::WriteAllText($m,$s,$u)
[IO.File]::WriteAllText($c,$director,$u)
Copy-Item (Join-Path $PSScriptRoot 'MusicLiveQueue.cs') $q
[IO.File]::WriteAllText($v,$manifest.Replace('version="1.6.19"','version="1.6.20"'),$u)
$ErrorActionPreference='Continue'
& $Dotnet build "$a\OmegaTube.csproj" -c Release --no-restore -v quiet
if($LASTEXITCODE){throw 'Build failed'}
'BUILD_1620_PASS'
