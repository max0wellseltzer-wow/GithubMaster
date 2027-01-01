# GithubMaster's one-line installer for Windows (PowerShell 5.1 or 7).
#
#   irm https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.ps1 | iex
#
# What it does, in order. Each step is skipped when what it makes is already there, so running it again is safe
# and is also how GithubMaster is repaired.
#   1. git            needed by every piece; installed with winget when missing
#   2. uv             the Python installer that does the rest (https://astral.sh/uv)
#   3. python         every hook runs `python`; when that is not a real python 3.11 or newer (Windows ships a
#                     Store stub of that name), uv installs 3.12 as `python`
#   4. ghm            the GithubMaster command, as a uv tool (`uv tool install`), on PATH
#   5. ghm setup      GithubMaster kept in %USERPROFILE%\.githubmaster\home, where hooks can find it across updates
#
# Settings, as environment variables set first ($env:GHM_TOOLS = "1"):
#   GHM_SOURCE   what to install (default: this repository's main branch). A folder works too.
#   GHM_TOOLS    "1": also install every program the pieces run (rtk, graphify, claude, Obsidian...)
#   GHM_NO_SHELL_EDIT "1": do not add uv's tool folder to the user PATH (the install proof sets it: a test
#                install leaves the real PATH alone)
# No administrator rights are needed.

$ErrorActionPreference = "Stop"
$Source = if ($env:GHM_SOURCE) { $env:GHM_SOURCE } else { "git+https://github.com/max0wellseltzer-wow/GithubMaster" }
# uv puts ghm in UV_TOOL_BIN_DIR when that is set (the install proof points it into a throwaway home)
$Bin = if ($env:UV_TOOL_BIN_DIR) { $env:UV_TOOL_BIN_DIR } else { Join-Path $HOME ".local\bin" }

function Say([string]$Text) { Write-Host "==> $Text" -ForegroundColor Cyan }
function Fail([string]$Text) { Write-Host "GithubMaster install stopped: $Text" -ForegroundColor Red; throw $Text }
function Have([string]$Name) { [bool](Get-Command $Name -ErrorAction SilentlyContinue) }
function Refresh-Path {
    # A program winget or uv just installed is on the PATH of new terminals; this one is given it here.
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [Environment]::GetEnvironmentVariable("Path", "User")
    # $Bin first, then this session's entries, then user/machine entries not already present (case-insensitive).
    $seen = @{}
    $parts = foreach ($p in (@($Bin) + @($env:Path, $user, $machine | ForEach-Object { $_ -split ";" }))) {
        if ($p -and -not $seen.ContainsKey($p.TrimEnd("\").ToLower())) { $seen[$p.TrimEnd("\").ToLower()] = $true; $p }
    }
    $env:Path = $parts -join ";"
}
function Python-Ok {
    # The Store stub is python.exe in WindowsApps; it opens the Store instead of running, so it is not counted.
    $found = Get-Command python -ErrorAction SilentlyContinue
    if (-not $found -or $found.Source -like "*\WindowsApps\*") { return $false }
    & python -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>$null
    return $LASTEXITCODE -eq 0
}

Refresh-Path

Say "1/5 git"
if (-not (Have git)) {
    if (-not (Have winget)) { Fail "git is missing and winget is not here. Install git from https://git-scm.com, then run this again." }
    winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
    Refresh-Path
    if (-not (Have git)) { Fail "git was installed but is not on PATH yet. Open a new terminal and run this again." }
}

Say "2/5 uv"
if (-not (Have uv)) {
    powershell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    Refresh-Path
    if (-not (Have uv)) { Fail "uv was installed but is not on PATH yet. Open a new terminal and run this again." }
}

Say "3/5 python"
if (-not (Python-Ok)) {
    uv python install 3.12 --default
    Refresh-Path
    if (-not (Python-Ok)) {
        Fail "uv installed python 3.12, but ``python`` is still not it. In Settings, Apps, Advanced app settings, App execution aliases, switch off python.exe and python3.exe, then run this again."
    }
}

Say "4/5 ghm"
uv tool install --force --python (Get-Command python).Source $Source
if ($LASTEXITCODE -ne 0) { Fail "uv could not install GithubMaster from $Source" }
if ($env:GHM_NO_SHELL_EDIT -ne "1") { uv tool update-shell 2>$null | Out-Null }   # "1": leave the user PATH as it is
Refresh-Path
if (-not (Have ghm)) { Fail "ghm was installed but is not on PATH yet. Open a new terminal and run this again." }

Say "5/5 ghm setup"
ghm setup --source $Source --force
if ($LASTEXITCODE -ne 0) { Fail "ghm setup could not finish from $Source" }
if ($env:GHM_TOOLS -eq "1") {
    Say "the programs the pieces run"
    ghm ready --all --install-tools
    if ($LASTEXITCODE -ne 0) { Fail "ghm ready --all --install-tools failed" }
}

Write-Host ""
Write-Host "GithubMaster is installed." -ForegroundColor Green -NoNewline
Write-Host " Open a NEW terminal, then:"
Write-Host "  ghm init        set up a folder, step by step"
Write-Host "  ghm help        every command"
