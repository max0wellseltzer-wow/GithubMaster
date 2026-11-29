# Stop hook: when /handoff left ~\.claude\handoff_pending, run the button (clear, paste, send) now that the turn is over.
$flag = Join-Path $HOME '.claude\handoff_pending'
if (-not (Test-Path $flag)) { exit 0 }
Remove-Item $flag
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File C:\Autotrade\brain\copy_handoff.ps1 -Delay 2'
