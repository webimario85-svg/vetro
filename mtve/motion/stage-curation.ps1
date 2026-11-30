param([Parameter(Mandatory=$true)][string]$Root,[Parameter(Mandatory=$true)][string]$Dotnet,[Parameter(Mandatory=$true)][string]$Genres)
$ErrorActionPreference='Stop'
$a=Join-Path $Root 'app\OmegaTube'
$m=Join-Path $a 'Ui\MusicScreen.cs'
$v=Join-Path $a 'tizen-manifest.xml'
$old=Join-Path $a 'bin\Release\tizen60\org.vetromusic.native-1.6.21.tpk'
$backup=Join-Path (Split-Path $Root -Parent) 'mtve-before-curation'
if(Test-Path $backup){throw 'backup exists'}
if((Get-FileHash $old).Hash -ne '958286AF5C1E3303053FC07DB272C8B815A275242B00B313320A1FA978E129BD'){throw 'old package changed'}
if((Get-FileHash $Genres).Hash -ne 'EFC79E4B92B6767C62EDC2EA180507DD8D4CDA1B27049822D75253A3A014ED1C'){throw 'genre hash'}
foreach($n in 'MusicCuration.cs','MusicProgramOpening.cs'){if(Test-Path "$a\Ui\$n"){throw 'collision'}}
if(Test-Path "$a\res\mtve-genres.tsv"){throw 'genre collision'}
$s=[IO.File]::ReadAllText($m).Replace("`r`n","`n")
$manifest=[IO.File]::ReadAllText($v)
if(!$manifest.Contains('version="1.6.21"')){throw 'version mismatch'}
function ReplaceOnce($old,$new){
 if(([regex]::Matches($script:s,[regex]::Escape($old))).Count -ne 1){throw "Anchor mismatch: $old"}
 $script:s=$script:s.Replace($old,$new)
}
ReplaceOnce 'private string queueBlock;' @'
private string queueBlock;
        private MusicCuration curation;
        private MusicProgramOpening openings;
        private int recordedGeneration=-1;
        private string bumperProgram;
'@
ReplaceOnce '            introPlayed = false;' @'
            if(curation==null) {
                try {
                    curation=new MusicCuration(Asset("mtve-genres.tsv"));
                    openings=new MusicProgramOpening(Tizen.Applications.Application.Current.DirectoryInfo.Resource,Tizen.Applications.Application.Current.DirectoryInfo.Data);
                    NativeCore.Log("MTVE curation tagged="+curation.Tagged);
                } catch(Exception ex) {NativeCore.Log("MTVE curation disabled "+ex.GetType().Name);}
            }
            if(liveDirector && curation!=null) SelectCurated();
            introPlayed = false;
'@
ReplaceOnce '        private void Next(bool naturalEnd = false)' @'
        private void SelectCurated() {
            if(!liveDirector||curation==null||directorShadow==null)return;
            try { NativeCore.Log("MTVE curation "+directorShadow.ActiveBlock+" "+curation.Select(clips,index,directorShadow.ActiveBlock)); }
            catch(Exception ex) {curation=null;NativeCore.Log("MTVE curation disabled "+ex.GetType().Name);}
        }
        private void Next(bool naturalEnd = false)
'@
ReplaceOnce '            string previous=clips[index].Id;' @'
            string previous=clips[index].Id;
            string previousProgram=directorShadow?.ActiveBlock;
'@
ReplaceOnce @'
            if (naturalEnd && playedMs >= BumperIntervalMs) StartBumper();
            else StartClip();
'@ @'
            SelectCurated();
            string opening=null;
            if(liveDirector && openings!=null) {
                try {opening=openings.Resolve(previousProgram,directorShadow?.ActiveBlock,naturalEnd);}
                catch(Exception ex){NativeCore.Log("MTVE opening rejected "+ex.GetType().Name);}
            }
            if(opening!=null) StartBumper(opening,directorShadow.ActiveBlock);
            else if (naturalEnd && playedMs >= BumperIntervalMs) StartBumper();
            else StartClip();
'@
ReplaceOnce '        private void StartBumper()' '        private void StartBumper(string asset="video/mtve-vinheta.mp4",string program=null)'


ReplaceOnce '                        ResourceUrl = Asset("video/mtve-vinheta.mp4"),' '                        ResourceUrl = Asset(asset),'
ReplaceOnce '                    bumper.Play();' @'
                    bumperProgram=program;
                    if(program!=null)NativeCore.Log("MTVE opening "+program+" PLAY");
                    bumper.Play();
'@
ReplaceOnce '            bumperFinishedToken = -1;' @'
            bumperFinishedToken = -1;
            bumperProgram=null;
'@
ReplaceOnce '                if (bumperFinishedToken == generation || DateTime.UtcNow >= bumperDeadline) FinishBumper();' @'
                if (bumperFinishedToken == generation || DateTime.UtcNow >= bumperDeadline) {
                    if(bumperProgram!=null)NativeCore.Log("MTVE opening "+bumperProgram+(bumperFinishedToken==generation?" FINISHED":" TIMEOUT"));
                    FinishBumper();
                }
'@
ReplaceOnce '                NativeCore.Log("MTVE first frame -> transparent");' @'
                NativeCore.Log("MTVE first frame -> transparent");
                if(curation!=null && recordedGeneration!=generation) {
                    recordedGeneration=generation;
                    curation.Played(clips[index]);
                }
'@
New-Item -ItemType Directory $backup|Out-Null
Copy-Item $m,$v,$old $backup
$u=New-Object Text.UTF8Encoding($false)
[IO.File]::WriteAllText($m,$s,$u)
[IO.File]::WriteAllText($v,$manifest.Replace('version="1.6.21"','version="1.6.22"'),$u)
foreach($n in 'MusicCuration.cs','MusicProgramOpening.cs'){Copy-Item "$PSScriptRoot\$n" "$a\Ui\$n"}
Copy-Item $Genres "$a\res\mtve-genres.tsv"
$ErrorActionPreference='Continue'
& $Dotnet build "$a\OmegaTube.csproj" -c Release --no-restore -v quiet
if($LASTEXITCODE){throw 'Build failed'}
'BUILD_1622_PASS'
