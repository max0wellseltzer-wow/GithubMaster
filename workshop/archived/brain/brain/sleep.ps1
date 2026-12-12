# The brain's sleep: drafts a REVIEW list in _sleep/ of what is said twice, what points nowhere and what is never read.
# It moves, merges and deletes nothing; Max answers each item. Nothing under ~/Private is read.
# Run from anywhere: powershell -File C:\Autotrade\brain\sleep.ps1 [-Replay [-Days N]] [-Print] [-SelfTest]
#   -Replay also reads the session transcripts (about 1.6 GB, slow): run it when no heavy job is running.
#   -Print prints the review and writes nothing. What it reads: _sleep\sources.txt.
param([switch]$Replay, [double]$Days = 0, [switch]$Print, [switch]$SelfTest)
$a = @()
if ($Replay) { $a += '--replay' }
if ($Days -gt 0) { $a += '--days', $Days }
if ($Print) { $a += '--print' }
if ($SelfTest) { $a += '--selftest' }
& python (Join-Path $PSScriptRoot 'sleep.py') @a
$code = $LASTEXITCODE
# Then the brain's half-life and the gists of its cold seeds (brain/halflife.py): consolidation is also forgetting.
if (-not $Print -and -not $SelfTest) { & python -I -B (Join-Path $PSScriptRoot 'halflife.py') --gists | Select-Object -Last 2 }
exit $code
