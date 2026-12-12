# The brain's vital signs in one look. Reads only; changes nothing.
# Run from anywhere: powershell -File C:\Autotrade\brain\pulse.ps1
# -Brief (the SessionStart hook): only lines that ask for action - a drifted genome, ripe seeds, open handoffs.
# Every line a hook prints is paid in every session (token audit 2026-10-30).
param([switch]$Brief)
$brain = $PSScriptRoot
$now = Get-Date

# Genome: is the backed-up charter the same as the live global CLAUDE.md?
$live = "$env:USERPROFILE\.claude\CLAUDE.md"
$copy = Join-Path $brain '_me\global-CLAUDE.md'
if (-not (Test-Path $live)) { $genome = 'MISSING live file' }
elseif (-not (Test-Path $copy)) { $genome = 'NO BACKUP: run snapshot.ps1' }
elseif ((Get-FileHash $live).Hash -eq (Get-FileHash $copy).Hash) { $genome = 'SAME' }
else { $genome = 'DRIFTED: run snapshot.ps1' }
if (-not $Brief -or $genome -ne 'SAME') { "GENOME     $genome" }

# Context: is the brain's "now" (CONTEXT.md) a day or more behind the newest work on HEAD? The nightly's own record
# commits carry no news. Brain-uses 2026-11-06: CONTEXT.md ended on 11-02 while Wave 1 and new rulings landed, unseen.
# Same rule as pulse_brief.py's context_line(): it is asked for the newest work, so the two cannot drift apart. The
# nightly's commits are recognised by the files they change (record files only), not by their message.
$ctxFile = Join-Path $brain 'CONTEXT.md'
if (-not (Test-Path $ctxFile)) { "CONTEXT    MISSING: brain/CONTEXT.md is what is true now and next" }
else {
    $inv = [Globalization.CultureInfo]::InvariantCulture
    $ctxDates = @(foreach ($m in (Select-String -Path $ctxFile -Pattern '^- (\d{4}-\d{2}-\d{2})\b' -Encoding UTF8)) {
        try { [datetime]::ParseExact($m.Matches[0].Groups[1].Value, 'yyyy-MM-dd', $inv) } catch { }
    })
    $work = python -B (Join-Path $brain 'pulse_brief.py') --newest-work 2>$null
    if (-not $ctxDates.Count) { "CONTEXT    NO DATED LINE: brain/CONTEXT.md lines start '- YYYY-MM-DD'" }
    elseif ("$work" -match '^\d{4}-\d{2}-\d{2}$') {
        $newest = @($ctxDates | Sort-Object)[-1]
        $behind = ([datetime]::ParseExact("$work", 'yyyy-MM-dd', $inv) - $newest).Days
        $nd = $newest.ToString('yyyy-MM-dd')
        if ($behind -ge 1) { "CONTEXT    STALE: its newest line is $nd, HEAD has work from $work ($behind d behind); add what is true now to brain/CONTEXT.md" }
        elseif (-not $Brief) { "CONTEXT    current: newest line $nd, newest work on HEAD $work" }
    }
    elseif (-not $Brief) { "CONTEXT    newest line $(@($ctxDates | Sort-Object)[-1].ToString('yyyy-MM-dd')); git cannot say how HEAD compares" }
}

if (-not $Brief) {
# Rhythm: when the brain last changed, by git and by file time.
$last = git -C $brain log -1 --format='%cr: %s' -- . 2>$null
"HEARTBEAT  $last"
# Counted by git, not a recursive scan: the scan read 6,865 files at every session start and ran out of memory.
$tracked = @(git -C $brain ls-files -- . 2>$null).Count
$week = @(git -C $brain log --since=7.days --name-only --format= -- . 2>$null | Where-Object { $_ } | Sort-Object -Unique).Count
"GROWTH     $tracked tracked files, $week changed in 7 days"
}

# Ideas: each one is a seed. Old seeds are ripe: bud them, cross them or compost them to _archive.
# Only the ripe ones are named; the growing ones cost a line each at every session start for nothing.
$ideas = @(Get-ChildItem (Join-Path $brain 'ideas') -File | Where-Object { $_.Name -ne '.gitkeep' })
$ripe = @($ideas | Where-Object { ($now - $_.LastWriteTime).TotalDays -ge 14 })
if (-not $Brief -or $ripe.Count) { "SEEDS      $($ideas.Count) in ideas/, $($ripe.Count) ripe" }
foreach ($i in $ripe) { "  $($i.Name)  $([int]($now - $i.LastWriteTime).TotalDays) d  RIPE (bud, cross or compost)" }

# Handoffs: the open heads (a note a later note continues is history), from handoff.py's pulse view, the same lines
# pulse_brief.py prints, so -Brief and the hook cannot drift (2026-11-07: the copy here and the one there had already
# drifted: 14 days against 2, and a title ending in "closed" dropped a note). A failure prints a status line.
$hpy = Join-Path $brain 'handoff.py'
$hout = @(& python -B $hpy pulse 2>&1)
if ($LASTEXITCODE -eq 0) { $hout } else { "HANDOFFS   unreadable: handoff.py pulse exited $LASTEXITCODE; run python brain/handoff.py brief" }

# Doubt: the last check of what the notes claim against the repo (brain/doubt.py). In -Brief it speaks only when the core a
# session starts from (L1 files, CONTEXT.md, the map, _me/) holds a wrong claim or a date came due: those ask for action now.
$checks = Join-Path $brain '_doubt\checks.tsv'
$chk = if (Test-Path $checks) { Get-Content $checks | Where-Object { $_ -and -not $_.StartsWith('#') } | Select-Object -Last 1 }
if ($chk) {
    $d = $chk -split "`t"
    $core = if ($d.Count -gt 9) { [int]$d[9] } else { 0 }
    $newDue = if ($d.Count -gt 11) { [int]$d[11] } else { 0 }
    # The antibody (columns 12-13 since 2026-11-07): rulings cited with no row in DECISIONS.md, and those new since the last check.
    $unruled = if ($d.Count -gt 12 -and $d[12] -and $d[12] -ne '-') { $d[12] } else { '' }
    $fresh = if ($d.Count -gt 13 -and $d[13] -and $d[13] -ne '-') { $d[13] } else { '' }
    $noRow = if ($unruled) { ", no row for $unruled" } else { '' }
    if (-not $Brief) { "DOUBT      $($d[0]): $($d[2]) claims, $($d[4]) wrong ($core in the core), $($d[5]) due, $($d[7]) healed$noRow; _doubt/$($d[8])" }
    elseif ($core -gt 0 -or $newDue -gt 0) { "DOUBT      $core wrong claim(s) in the core, $newDue date(s) due: brain/_doubt/$($d[8])" }
    if ($Brief -and $fresh) { "DOUBT      newly cited with no row in DECISIONS.md: $fresh; brain/_doubt/$($d[8])" }
} elseif (-not $Brief) { "DOUBT      never: run python -I -B brain\doubt.py" }

if ($Brief) { return }
# Lineage: how many births are on record.
$lin = Join-Path $brain '_lineage.md'
$births = if (Test-Path $lin) { @(Select-String -Path $lin -Pattern '^- ').Count } else { 0 }
"LINEAGE    $births line(s) in _lineage.md"

# Skill Atlas: what the last build saw and whether that build is the published one (reads state.json only).
$ast = Join-Path $env:USERPROFILE '.claude\skill-atlas-state\state.json'
if (Test-Path $ast) {
    $a = Get-Content $ast -Raw | ConvertFrom-Json
    $pub = if ($a.built -and $a.built -eq $a.published) { 'published' } else { 'NOT published yet' }
    "ATLAS      build $($a.built), $($a.count) skills, $pub"
} else { "ATLAS      never built: run python -B atlas\build.py" }

# Sleep: when sleep.ps1 last ran, its Merkle root and how many items its REVIEW asked Max about.
$roots = Join-Path $brain '_sleep\roots.tsv'
$slept = if (Test-Path $roots) { Get-Content $roots | Where-Object { $_ -and -not $_.StartsWith('#') } | Select-Object -Last 1 }
if ($slept) {
    $c = $slept -split "`t"
    "SLEPT      $($c[0]), root $($c[1]), $($c[4]) item(s) in $($c[5])"
} else { "SLEPT      never: run sleep.ps1" }

# Half-life: how long a fact lives before it is changed, measured from git (brain/halflife.py writes _doubt/halflife.tsv).
$hl = Join-Path $brain '_doubt\halflife.tsv'
if (Test-Path $hl) { "HALFLIFE   $((Get-Content $hl -TotalCount 1).Substring(2))" }
else { "HALFLIFE   never measured: run python -I -B brain\halflife.py --gists" }

# Reflexes: scars that fire while an agent works (reflexes.tsv, brain/reflex.py). A reflex earns its place by firing.
$rx = Join-Path $brain 'reflexes.tsv'
$fired = Join-Path $brain '_reflex\fired.tsv'
if (Test-Path $rx) {
    $n = @(Get-Content $rx | Where-Object { $_ -and -not $_.StartsWith('#') }).Count
    $f30 = 0
    if (Test-Path $fired) {
        foreach ($row in Get-Content $fired) {
            if ($row -and -not $row.StartsWith('#') -and $row.Length -ge 19 -and [datetime]$row.Substring(0, 19) -gt $now.AddDays(-30)) { $f30++ }
        }
    }
    "REFLEX     $n reflexes, $f30 fire(s) in 30 days (python -I -B brain\reflex.py rent)"
}
