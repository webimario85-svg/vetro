param([Parameter(Mandatory=$true)][string]$Root,[Parameter(Mandatory=$true)][string]$Dotnet)
$ErrorActionPreference='Stop'
$a=Join-Path $Root 'app\OmegaTube'
$c=Join-Path $a 'Ui\MusicDirectorShadow.cs'
$m=Join-Path $a 'Ui\MusicScreen.cs'
$v=Join-Path $a 'tizen-manifest.xml'
$old=Join-Path $a 'bin\Release\tizen60\org.vetromusic.native-1.6.20.tpk'
$backup=Join-Path (Split-Path $Root -Parent) 'mtve-before-grade-live'
if(Test-Path $backup){throw 'Backup already exists'}
if((Get-FileHash $old).Hash -ne 'F49EF7AC0C5A791B1648A9C8CEB1C305EC947DFC4EA79AE4947B0DEDFD719A20'){throw 'package changed'}
$s=[IO.File]::ReadAllText($c).Replace("`r`n","`n")
$screen=[IO.File]::ReadAllText($m)
$manifest=[IO.File]::ReadAllText($v)
function ReplaceOnce($old,$new){
 if(([regex]::Matches($script:s,[regex]::Escape($old))).Count -ne 1){throw "Anchor mismatch: $old"}
 $script:s=$script:s.Replace($old,$new)
}
ReplaceOnce 'private readonly string[] grade;' @'
private string[] grade;
    private readonly string[] defaultGrade;
    private readonly string livePath;
    private string revision="default", rejected;
'@
ReplaceOnce 'internal MusicDirectorShadow(string path) { grade=LoadGrade(File.ReadAllLines(path)); }' @'
internal MusicDirectorShadow(string path,string overridePath=null) {
        grade=defaultGrade=LoadGrade(File.ReadAllLines(path));
        livePath=overridePath;
    }
    internal string GradeRevision => revision;
    internal void ReloadGrade(Action<string> log) {
        if(livePath==null) return;
        try {
            string actual="default"; string[] candidate=defaultGrade;
            if(File.Exists(livePath)) {
                if(new FileInfo(livePath).Length>65536) throw new FormatException("grade size");
                byte[] data=File.ReadAllBytes(livePath);
                if(data.Length>65536) throw new FormatException("grade size");
                using(var sha=System.Security.Cryptography.SHA256.Create()) {
                    actual=BitConverter.ToString(sha.ComputeHash(data)).Replace("-","").ToLowerInvariant();
                }
                if(actual==revision) return;
                var text=System.Text.Encoding.ASCII.GetString(data);
                if(!text.EndsWith("\n") || text.Contains("\r")) throw new FormatException("grade newline");
                var lines=text.Substring(0,text.Length-1).Split('\n');
                candidate=LoadGrade(lines);
            }
            if(actual!=revision) {
                grade=candidate;revision=actual;rejected=null;
                log("MTVE grade applied "+revision);
            }
        } catch(Exception ex) {
            string reason=ex.GetType().Name;
            if(reason!=rejected){rejected=reason;log("MTVE grade rejected "+reason);}
        }
    }
'@
ReplaceOnce 'DateTime local=DateTime.UtcNow.AddHours(-3);' 'if(boundary) ReloadGrade(log); DateTime local=DateTime.UtcNow.AddHours(-3);'
$anchor='new MusicDirectorShadow(Asset("mtve-grade.tsv"))'
if(([regex]::Matches($screen,[regex]::Escape($anchor))).Count -ne 1 -or !$manifest.Contains('version="1.6.20"')){throw 'screen/version mismatch'}
$screen=$screen.Replace($anchor,'new MusicDirectorShadow(Asset("mtve-grade.tsv"),System.IO.Path.Combine(Tizen.Applications.Application.Current.DirectoryInfo.Data,"mtve-grade-live.tsv"))')
New-Item -ItemType Directory $backup|Out-Null
Copy-Item $c,$m,$v,$old $backup
$u=New-Object Text.UTF8Encoding($false)
[IO.File]::WriteAllText($c,$s,$u);[IO.File]::WriteAllText($m,$screen,$u)
[IO.File]::WriteAllText($v,$manifest.Replace('version="1.6.20"','version="1.6.21"'),$u)
$ErrorActionPreference='Continue'
& $Dotnet build "$a\OmegaTube.csproj" -c Release --no-restore -v quiet
if($LASTEXITCODE){throw 'Build failed'}
'BUILD_1621_PASS'
