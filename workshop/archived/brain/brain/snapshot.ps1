# Back up the memory files the brain needs to restart work alone (fire drill 1, 2026-10-27).
# _me/ holds the current copy. Files outside any repo also get a dated copy in _archive/ when they change;
# repo files do not, because git already keeps their history.
# It also writes _me/autotrade-now.md: what the root repo and its projects look like right now.
# Run from anywhere: powershell -File C:\Autotrade\brain\snapshot.ps1
$brain = $PSScriptRoot
$root = Split-Path $brain -Parent
$day = Get-Date -Format 'yyyy-MM-dd'

# name in _me/ = source, and whether it lives outside any repo
$sources = [ordered]@{ 'global-CLAUDE.md' = @("$env:USERPROFILE\.claude\CLAUDE.md", $true)
                       'DECISIONS.md'     = @("$root\DECISIONS.md", $false)
                       'root-CLAUDE.md'   = @("$root\CLAUDE.md", $false)
                       'land-a-change-SKILL.md' = @("$root\skill-library\land-a-change\SKILL.md", $false) }
# Newest by the date and version in the name (RESTART_2026-10-29_v8.md), never by modified time: v4 was edited after
# v7 and was copied here as "newest" until 2026-10-29.
$restart = Get-ChildItem "$root\plans\RESTART_*.md" -ErrorAction SilentlyContinue |
    Sort-Object { if ($_.Name -match 'RESTART_(\d{4}-\d{2}-\d{2})(?:_v(\d+))?') { '{0}_{1:D4}' -f $matches[1], [int]$matches[2] } else { '' } } |
    Select-Object -Last 1
if ($restart) { $sources['RESTART-newest.md'] = @($restart.FullName, $false) }
foreach ($p in Get-ChildItem $root -Directory) {
    $c = Join-Path $p.FullName 'CLAUDE.md'
    if ($p.Name -ne 'brain' -and (Test-Path $c)) { $sources["projects\$($p.Name)-CLAUDE.md"] = @($c, $false) }
}
New-Item -ItemType Directory -Force (Join-Path $brain '_me\projects') | Out-Null

foreach ($name in $sources.Keys) {
    $src, $outside = $sources[$name]
    if (-not (Test-Path $src)) { "MISSING $src"; continue }
    $cur = Join-Path $brain "_me\$name"
    if ((Test-Path $cur) -and (Get-FileHash $cur).Hash -eq (Get-FileHash $src).Hash) { "SAME $name"; continue }
    # A backup must never be replaced by an emptied or gutted file (2026-11-03: root CLAUDE.md was emptied, and this
    # loop copied the 0 bytes over the good backup). Refuse an empty source, or one under half the backup's size.
    $newLen = (Get-Item $src).Length
    $oldLen = if (Test-Path $cur) { (Get-Item $cur).Length } else { 0 }
    if ($newLen -eq 0 -or ($oldLen -gt 0 -and $newLen -lt $oldLen / 2)) {
        "REFUSED ${name}: the source is $newLen bytes against a $oldLen-byte backup; kept the backup. Copy it by hand if the shrink is meant."
        continue
    }
    Copy-Item $src $cur
    if ($outside) {
        Copy-Item $src (Join-Path $brain "_archive\$day`_$(Get-Date -Format 'HHmm')_$name")
        Add-Content (Join-Path $brain '_the-move\move-log.md') "- ${day}: snapshot of $src -> _me/$name" -Encoding utf8
    }
    "SAVED $name"
}

# Max's terminal buttons mod lives outside any repo: keep a current copy in _me/mods/max-buttons, with its store (his
# saved prompts) and the prompt index, and a dated zip in _archive/ when any of it changed.
$mod = "$env:USERPROFILE\.claude\mods\max-buttons"
$modCopy = Join-Path $brain '_me\mods\max-buttons'
$modExtra = [ordered]@{ 'store.json' = "$env:USERPROFILE\.claude\plugins\store\max-buttons_inline-93a2b27c71d9.json"
                        'found_prompts.json' = "$env:USERPROFILE\.claude\mods-data\max-buttons\found_prompts.json" }
# One hash for a folder: every file's path and content, leaving out backups and Python's cache.
function TreeHash($dir) {
    $rows = Get-ChildItem $dir -Recurse -File -Force | Where-Object { $_.Name -notmatch '\.bak-' -and $_.FullName -notmatch '__pycache__' } |
        Sort-Object FullName | ForEach-Object { "$($_.FullName.Substring($dir.Length)) $((Get-FileHash $_.FullName).Hash)" }
    (Get-FileHash -InputStream ([IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes(($rows -join "`n"))))).Hash
}
if (-not (Test-Path $mod)) { "MISSING $mod" }
else {
    $stage = Join-Path $env:TEMP 'brain-mod-stage'
    robocopy $mod $stage /MIR /XF *.bak-* *.pyc /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
    foreach ($n in $modExtra.Keys) { if (Test-Path $modExtra[$n]) { Copy-Item $modExtra[$n] (Join-Path $stage $n) } }
    if ((Test-Path $modCopy) -and (TreeHash $stage) -eq (TreeHash $modCopy)) { "SAME mods\max-buttons" }
    else {
        robocopy $stage $modCopy /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
        $zip = "$day`_$(Get-Date -Format 'HHmm')_max-buttons.zip"
        Compress-Archive -Path "$stage\*" -DestinationPath (Join-Path $brain "_archive\$zip")
        Add-Content (Join-Path $brain '_the-move\move-log.md') "- ${day}: snapshot of $mod (plus its store and found_prompts.json) -> _me/mods/max-buttons, zip in _archive/$zip" -Encoding utf8
        "SAVED mods\max-buttons"
    }
}

# Autotrade now: the root's branch and last commits, and each project's head.
$now = @("# Autotrade now (written by snapshot.ps1 at $(Get-Date -Format 'yyyy-MM-dd HH:mm'); do not edit)", '',
         "Root branch: $(git -C $root branch --show-current)", '', '## Last 10 root commits', '```')
$now += git -C $root log -10 --format='%h %ad %s' --date=short
$now += '```', '', '## Project heads (submodules: the commit the root points to)', '```'
$now += git -C $root submodule status 2>$null
$now += '```'
Set-Content (Join-Path $brain '_me\autotrade-now.md') $now -Encoding utf8
"WROTE autotrade-now.md"

# Skill Atlas: rebuild the page only when the library changed (SAME otherwise).
try {
    $atlas = python -B (Join-Path $brain 'atlas\build.py') --if-stale --quick 2>&1 | Select-Object -Last 1
    "ATLAS      $atlas"
} catch { "ATLAS      build failed: $($_.Exception.Message)" }

# Harness copies of Max's own rule files follow their originals.
try {
    python -X utf8 -B (Join-Path (Split-Path $brain -Parent) 'protocols\harnesses\refresh.py') 2>&1 | Select-Object -Last 1
} catch { "HARNESSES  refresh failed: $($_.Exception.Message)" }

# Doubt: check what the notes claim against the repo as it is now (brain/doubt.py; reads the notes, writes only brain/_doubt/).
try { python -I -B (Join-Path $brain 'doubt.py') 2>&1 | Select-Object -Last 1 }
catch { "DOUBT      check failed: $($_.Exception.Message)" }
