# procs.ps1: top memory users with start time and a trimmed command line. Reads only.
$os = Get-CimInstance Win32_OperatingSystem
"free MB {0} of {1}; commit free MB {2}" -f [int]($os.FreePhysicalMemory/1024), [int]($os.TotalVisibleMemorySize/1024), [int]($os.FreeVirtualMemory/1024)
Get-CimInstance Win32_Process | Sort-Object WorkingSetSize -Descending | Select-Object -First 22 | ForEach-Object {
  $c = "$($_.CommandLine)" -replace 'C:\\Users\\Max\\AppData\\Local\\Programs\\Python\\Python313\\','' -replace '\s+',' '
  if ($c.Length -gt 135) { $c = $c.Substring(0,135) }
  "{0,6} {1,5}MB parent {2,6} {3:MM-dd HH:mm} {4,-16} {5}" -f $_.ProcessId, [int]($_.WorkingSetSize/1MB), $_.ParentProcessId, $_.CreationDate, $_.Name.Substring(0,[Math]::Min(16,$_.Name.Length)), $c
}
