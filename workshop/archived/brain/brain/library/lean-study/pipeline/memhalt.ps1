# memhalt.ps1: pause or resume one process by id; a paused process keeps its state, loses no work and needs no restart.
#   powershell -File memhalt.ps1 halt <pid> <expected-name-fragment>   suspends it and hands its RAM back at once
#   powershell -File memhalt.ps1 resume <pid>                          lets it run again (safe to run twice)
#   powershell -File memhalt.ps1 state <pid>                           prints name, MB, thread states
param([string]$op, [int]$id, [string]$expect = "")
Add-Type -Namespace M -Name N -MemberDefinition @'
[DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr h);
[DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr h);
[DllImport("psapi.dll")] public static extern bool EmptyWorkingSet(IntPtr h);
'@
$p = Get-Process -Id $id -ErrorAction SilentlyContinue
if (-not $p) { "pid $id not running"; exit 0 }
if ($op -eq "halt") {
  $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$id").CommandLine
  if ($expect -and $cmd -notlike "*$expect*") { "REFUSED: pid $id is not $expect"; exit 2 }
  [void][M.N]::NtSuspendProcess($p.Handle); [void][M.N]::EmptyWorkingSet($p.Handle)
} elseif ($op -eq "resume") {
  [void][M.N]::NtResumeProcess($p.Handle)
}
$p.Refresh()
$waits = ($p.Threads | ForEach-Object { "$($_.WaitReason)" } | Group-Object | ForEach-Object { "$($_.Name)=$($_.Count)" }) -join " "
"{0} pid {1} now {2} MB; threads: {3}" -f $p.Name, $id, [int]($p.WorkingSet64/1MB), $waits
$os = Get-CimInstance Win32_OperatingSystem
"free MB {0}" -f [int]($os.FreePhysicalMemory/1024)
