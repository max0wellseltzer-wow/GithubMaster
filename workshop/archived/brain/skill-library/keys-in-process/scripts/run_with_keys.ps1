<#
.SYNOPSIS
  Run one command with API keys loaded from Max's Windows user environment into THIS process only. The values are never
  printed, never put on a command line, and never written anywhere; only "NAME loaded (N characters)" is shown.

.EXAMPLE
  powershell -File run_with_keys.ps1 -Names ALPACA_KEY_ID,ALPACA_SECRET -Dir C:\Autotrade -Run "python -I tools\doctor.py --network"
  powershell -File run_with_keys.ps1 -Names POLYGON_API_KEY -Dir C:\Autotrade -Run "python tools\nightly.py --only crosscheck-massive"

.NOTES
  Why: setx / the Environment Variables dialog only reach programs started AFTER the change. A Claude Code session that
  started earlier cannot see the keys until it restarts; this loads them for one command without a restart.
  A missing name is reported and the command does not run (exit 3), so a half-configured run never starts.
  The command text is shown back before it runs; never put a key into -Run itself.
#>
param(
    [string[]]$Names,
    [string]$Run,
    [string]$Dir = (Get-Location).Path,
    [switch]$Inventory,
    [string]$Pattern = 'KEY|TOKEN|API|SECRET|PASSWORD'
)

# -Inventory: names and lengths only, User + Machine, nothing is loaded or run (2026-10-22 L11276)
if ($Inventory) {
    foreach ($scope in 'User', 'Machine') {
        $all = [Environment]::GetEnvironmentVariables($scope)
        foreach ($n in ($all.Keys | Where-Object { $_ -match $Pattern } | Sort-Object)) {
            Write-Output "$n  $scope  set ($($all[$n].Length) characters)"
        }
    }
    exit 0
}
if (-not $Names -or -not $Run) { Write-Output "need -Names and -Run (or -Inventory)"; exit 2 }

$missing = @()
# powershell -File hands "A,B" over as ONE string, not an array: split it ourselves
$Names = $Names | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ }
foreach ($n in $Names) {
    $v = [Environment]::GetEnvironmentVariable($n, 'User')
    if (-not $v) { $v = [Environment]::GetEnvironmentVariable($n, 'Machine') }
    if (-not $v) { $v = [Environment]::GetEnvironmentVariable($n, 'Process') }
    if (-not $v) { $missing += $n; continue }
    Set-Item -Path "Env:$n" -Value $v
    Write-Output "$n loaded ($($v.Length) characters)"
}
if ($missing.Count -gt 0) { Write-Output ("not set in Windows: " + ($missing -join ', ') + " - nothing was run"); exit 3 }

Remove-Item Env:NoDefaultCurrentDirectoryInExePath -ErrorAction SilentlyContinue
Set-Location $Dir
Write-Output "running in ${Dir}: $Run"
Invoke-Expression $Run
exit $LASTEXITCODE
