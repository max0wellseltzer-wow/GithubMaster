---
name: running-guard
description: Every replace, stop, disable or remove of a scheduled task, service or long-running process first checks whether it is RUNNING and refuses (unless -Force) - because re-registering a task kills its current run. Prove the guard on a throwaway probe task before trusting it, and scan scripts with scripts/check_guard.py. Use before running or writing Register-ScheduledTask -Force, Unregister-ScheduledTask, Stop-/Disable-/Set-ScheduledTask, schtasks /delete|/end|/change|/create /f, Stop-/Restart-Service, sc stop|delete, Stop-Process; whenever changing the nightly job's time or settings; and whenever someone says "just re-register it" or "reschedule the task".
---

# running-guard

On 2026-10-12 at 22:30 the nightly job was running. Moving it to 02:00 meant re-registering the scheduled task
(`Register-ScheduledTask -Force`), and that stopped the run on the spot (exit 0xC000013A, "terminated by Ctrl+C").
It left a lock held by a dead pid, which luckily cleared itself. Nothing warned, because "replace" does not sound
like "stop". On Windows Task Scheduler it is one.

## The procedure

1. **Before touching a task or service, look:**
   `Get-ScheduledTask -TaskName <name> | Select-Object TaskName, State` (or `Get-Service <name>`). If State is
   Running, wait for it to finish, or ask Max whether stopping this run is acceptable. Say what the run is doing.
2. **In scripts, put the guard in front of every destructive line** (the tools/schedule_nightly.ps1 form):
   ```powershell
   function Stop-IfRunning([string]$what) {
       $task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
       if ($task -and $task.State -eq 'Running' -and -not $Force) {
           "'$name' is running now; $what it would stop the run. Wait, or add -Force."; exit 1
       }
   }
   Stop-IfRunning 'changing'
   Register-ScheduledTask -Force -TaskName $name ...
   ```
3. **Prove the guard on a probe, never on the real task:** register a throwaway task (`AutotradeProbeGuard`) whose
   action is `powershell -Command Start-Sleep 120`, start it, and run the script against the probe name. It must
   refuse while the probe runs, succeed after the probe ends, and succeed with -Force. Then remove the probe. That
   is how fc0ecfc was proven.
4. **Scan:** `python .claude/skills/running-guard/scripts/check_guard.py <files>`. Each UNGUARDED line needs a
   guard within 15 lines above it, or `# guard-ok: <why>` (for example, a child process this script just started).
5. **After any change**, read the task back (`Get-ScheduledTask ... | Get-ScheduledTaskInfo`: NextRunTime,
   LastTaskResult), and say in the report whether a run was in progress.

## Rules
- Stale locks are not proof a job is dead. Check the process, and never delete a lock another live run holds
  (writer-pen: liveness is not staleness).
- `-Force` exists for Max. A session uses it only with his go-ahead for that run.
- Disabled tasks stay disabled: `tv-forward-1h` (its live Kraken pull breaks D74(c)) is never re-enabled, guard or not.

## Tests and real run
`python -m pytest -q .claude/skills/running-guard/scripts/test_check_guard.py` (15 tests): 8 destructive shapes
flagged, 4 guard forms accepted (including fc0ecfc's `Where-Object State -eq 'Running'`, which a first draft
missed), a guard too far above, creates without -Force, comments and waivers, and the CLI. Before and after the real
fix: tools/schedule_nightly.ps1 at 8a7069d had 2 UNGUARDED (lines 30 and 50), at fc0ecfc and at main 0. Across the
repo's 54 .ps1/.bat/.cmd/.sh/tools/*.py files, 0 unguarded (2026-10-13).

`python scripts/check_guard.py --selftest` checks the detection on synthetic scripts (touches no task or service).

Related: long-job, windows-gotchas, writer-pen, memory-gate.

## Mining check (2026-10-16): covered, no gap

Candidate #38 "scheduled-task guard" from transcript 4443f5bc is this skill's own origin: the nightly run killed by
re-registering its task (line ~795, 2026-10-12 22:30), the guard written (~963), and the throwaway probe task that
proved it (~1558, 2026-10-13 06:27Z, fc0ecfc). Nothing in the later transcript (to 2026-10-16 02:11Z) shows a task
touched without the guard, so no new text is needed. If a future miner finds this candidate again, the check is:
`python scripts/check_guard.py <changed .ps1/.bat/.py files>` reports 0 UNGUARDED.
