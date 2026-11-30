param([Parameter(Mandatory=$true)][uri]$TvApi,[Parameter(Mandatory=$true)][string]$Output)
$ErrorActionPreference='Stop'
# Read only the playback evidence, not raw account/token logs.
if($TvApi.Scheme -ne 'http' -and $TvApi.Scheme -ne 'https'){throw 'Invalid API URI'}
$cmd='p=/home/owner/apps_rw/org.vetromusic.native/data/omega.log; stat -c "%i %Y %s" "$p"; head -1 "$p"; tail -1 "$p" | cut -c1-30; grep -E "app: MTVE (loader -> clip|first frame -> transparent|bumper)|playability LOGIN_REQUIRED" "$p" | cut -c1-220; stat -c "%i %Y %s" "$p"'
$r=Invoke-RestMethod ([uri]::new($TvApi,'/exec')) -Method Post -ContentType 'application/json' -Body (@{cmd=$cmd}|ConvertTo-Json -Compress) -TimeoutSec 10
if(!$r.ok){throw 'TV unavailable'}
$lines=@($r.output.Trim() -split "`n"|ForEach-Object {$_.TrimEnd("`r")})
if($lines.Count -lt 4 -or $lines[0] -ne $lines[-1] -or $lines[0] -notmatch '^\d+ \d+ \d+$'){throw 'Log unavailable or changed during read'}
$st=$lines[0].Split(' ')
if($lines[2] -notmatch '^\[\s*(\d+(?:\.\d+)?)\]'){throw 'No last offset'}
$offset=[double]::Parse($Matches[1],[Globalization.CultureInfo]::InvariantCulture)
$events=@();if($lines.Count -gt 4){$events=@($lines[3..($lines.Count-2)])}
$first=@($events|Where-Object {$_ -match 'app: MTVE loader -> clip'})|Select-Object -First 1
if(!$first){throw 'No playback session evidence'}
$snapshot=@{session=($st[0]+':'+$lines[1]+':'+$first);mtime=[long]$st[1];last_offset=$offset;lines=$events}
$snapshot|ConvertTo-Json -Depth 5|Set-Content $Output -Encoding UTF8
