# paused.ps1: list python processes whose threads are all suspended, twice, some seconds apart. Reads only.
foreach ($round in 1..2) {
  Get-Process python,pythonw -ErrorAction SilentlyContinue | ForEach-Object {
    $t = $_.Threads; $s = ($t | Where-Object { $_.WaitReason -eq 'Suspended' }).Count
    if ($s -gt 0) {
      $c = (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine
      if ($c -and $c.Length -gt 110) { $c = $c.Substring(0,110) }
      "round $round pid $($_.Id) started $($_.StartTime.ToString('HH:mm')) threads $($t.Count) suspended $s : $c"
    }
  }
  if ($round -eq 1) { Start-Sleep -Seconds 8 }
}
"checked $(Get-Date -Format HH:mm)"
