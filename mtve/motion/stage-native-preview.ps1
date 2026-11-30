param([Parameter(Mandatory=$true)][string]$Root,[Parameter(Mandatory=$true)][string]$MediaRoot,[Parameter(Mandatory=$true)][string]$Renders,[Parameter(Mandatory=$true)][string]$Dotnet)
$ErrorActionPreference='Stop'
$source=$PSScriptRoot
$a=Join-Path $Root 'app\OmegaTube'
$m=Join-Path $a 'Ui\MusicScreen.cs';$v=Join-Path $a 'tizen-manifest.xml'
$backup=Join-Path (Split-Path $Root -Parent) 'mtve-before-1.6.18'
if(Test-Path $backup){throw 'Backup exists; inspect manually before retry'}
$u=New-Object Text.UTF8Encoding($false)
$s=[IO.File]::ReadAllText($m).Replace("`r`n","`n")
$manifest=[IO.File]::ReadAllText($v)
function ReplaceAnchor($s,$old,$new){if(!$s.Contains($old)){throw "Missing anchor: $old"};$s.Replace($old,$new)}
$s=ReplaceAnchor $s 'private readonly MusicWeather weather;' "private readonly MusicWeather weather;`n        private readonly MusicUpNext upNext;"
$s=ReplaceAnchor $s 'creditsCard.Hide();' 'creditsCard.Hide();'
$s=ReplaceAnchor $s 'weather = new MusicWeather(Root, Asset("images/mtve-weather-compact.png"));' ('weather = new MusicWeather(Root, Asset("images/mtve-weather-compact.png"));'+"`n            "+'upNext = new MusicUpNext(Root, Asset("images/mtve-qa-up-next.png"));')
$s=ReplaceAnchor $s '            weather.Hide();' ("            weather.Hide();`n            upNext.Hide();")
$s=ReplaceAnchor $s '            weather.Poll(playing && !covered && creditsMode == 0 && stats.DurationMs > 0 && stats.DurationMs - stats.PositionMs > 14000);' @'
            bool eligible = playing && !covered && creditsMode == 0 && stats.DurationMs > 0;
            // Opt-in via a data-directory flag; default production behavior is unchanged.
            bool enablePreview = System.IO.File.Exists(System.IO.Path.Combine(Tizen.Applications.Application.Current.DirectoryInfo.Data,"mtve-preview-overlays"));
            bool showingNext = upNext.Poll(enablePreview && eligible, stats.PositionMs, stats.DurationMs-stats.PositionMs, index+1<clips.Length?clips[index+1]:null);
            weather.Poll(eligible && !showingNext && stats.DurationMs - stats.PositionMs > 14000);
'@
$s=ReplaceAnchor $s 'else if (key == "Return" || key == "Enter") { App.Push(new AccountScreen(App)); }' 'else if (key == "Up") { App.Push(new MusicPreviewScreen(App)); } else if (key == "Return" || key == "Enter") { App.Push(new AccountScreen(App)); }'
$manifest=ReplaceAnchor $manifest 'version="1.6.17"' 'version="1.6.18"'
$intake=[IO.File]::ReadAllText("$source\..\assets\intake-manifest.json")|ConvertFrom-Json
$programs=[IO.File]::ReadAllText("$source\..\assets\program-preview-manifest.json")|ConvertFrom-Json
$assets=@(@{src=(Join-Path $Renders $intake.render.file);dst="$a\res\video\mtve-qa-ident.mp4";hash=$intake.render.sha256})
foreach($id in 'flashback','volume','mix-brasil'){
 $row=@($programs.programs|Where-Object {$_.file -like "program-$id-1080p-*"})
 if($row.Count -ne 1){throw "Invalid program $id"}
 $assets+=@{src=(Join-Path $Renders $row[0].file);dst="$a\res\video\mtve-qa-$id.mp4";hash=$row[0].sha256}
}
$row=@($intake.visuals|Where-Object slot -eq 'overlays/up-next')
if($row.Count -ne 1){throw 'invalid overlay'}
$assets+=@{src=(Join-Path $MediaRoot $row[0].relative_path);dst="$a\res\images\mtve-qa-up-next.png";hash=$row[0].sha256}
foreach($x in $assets){if((Get-FileHash $x.src).Hash -ne $x.hash -or (Test-Path $x.dst)){throw "Asset integrity or collision: $($x.dst)"}}
foreach($n in 'MusicPreviewScreen.cs','MusicUpNext.cs'){if(Test-Path "$a\Ui\$n"){throw "Source collision: $n"}}
New-Item -ItemType Directory $backup|Out-Null
Copy-Item $m,$v $backup
$oldPackage="$a\bin\Release\tizen60\org.vetromusic.native-1.6.17.tpk"
if(Test-Path $oldPackage){Copy-Item $oldPackage $backup}
foreach($x in $assets){Copy-Item $x.src $x.dst}
foreach($n in 'MusicPreviewScreen.cs','MusicUpNext.cs'){Copy-Item "$source\$n" "$a\Ui\$n"}
[IO.File]::WriteAllText($m,$s,$u);[IO.File]::WriteAllText($v,$manifest,$u)
$ErrorActionPreference='Continue'
& $Dotnet build "$a\OmegaTube.csproj" -c Release --no-restore -v quiet
if($LASTEXITCODE){throw 'Build failed'}
'BUILD_1618_PASS'
