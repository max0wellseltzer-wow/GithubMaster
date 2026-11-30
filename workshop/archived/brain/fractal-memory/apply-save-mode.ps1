# apply-save-mode.ps1: turn on every save-mode upgrade on Max's PC in one go.
# Why a script: the cloud's safety check will not let Claude change Claude's own settings or hooks,
# so Max runs this himself. Every step is idempotent: running it twice changes nothing more.
#
# How to run (PowerShell):
#   cd C:\brain
#   powershell -ExecutionPolicy Bypass -File fractal-memory\apply-save-mode.ps1
# Optional: -Preset x-apex   (default lean-long, the preset with the most measured runs)
#           -GithubMaster D:\somewhere\GithubMaster   (if GithubMaster is not next to brain)
param(
    [string]$Preset = "lean-long",
    [string]$GithubMaster = ""
)
$ErrorActionPreference = "Stop"
$brain = Split-Path -Parent $PSScriptRoot
Set-Location $brain
Write-Host "brain folder: $brain"

Write-Host "`n[1/5] start-up cost BEFORE"
python fractal-memory/free.py startup-cost

Write-Host "`n[2/5] wire save-mode hooks (core printed at start, brace injected on matching prompts, status line)"
python fractal-memory/free.py wire

Write-Host "`n[3/5] git hook: repack memory packs after every commit"
python fractal-memory/free.py githook

Write-Host "`n[4/5] apply GithubMaster preset '$Preset'"
if (-not $GithubMaster) {
    foreach ($c in @((Join-Path (Split-Path -Parent $brain) "GithubMaster"), "C:\GithubMaster")) {
        if (Test-Path (Join-Path $c "loadout\presets\presetGHM.py")) { $GithubMaster = $c; break }
    }
}
if ($GithubMaster -and (Test-Path (Join-Path $GithubMaster "loadout\presets\presetGHM.py"))) {
    python (Join-Path $GithubMaster "loadout\presets\presetGHM.py") apply $Preset $brain
} else {
    Write-Host "SKIPPED: GithubMaster not found. Rerun with -GithubMaster <folder>."
}

Write-Host "`n[5/5] start-up cost AFTER"
python fractal-memory/free.py startup-cost

Write-Host "`nDone. Paste everything above back to Claude."
