---
name: scheduled-run-forensics
description: Answer "did the scheduled task run, and if not, why?" in one READ-ONLY command - state, last run, decoded last result (0xC000013A console closed, timeouts), time limit against the job's real duration, WakeToRun, StartWhenAvailable and logon mode, the task's scheduler history events (or that the history log is off), sleep, wake, shutdown and crash events, a lock file's age, a log tail, and which session transcript ended or re-registered the task - with a verdict RAN-OK, RAN-FAILED, RUNNING, NOT-RUN-IN-WINDOW, DISABLED or NOT-REGISTERED. Never registers, starts, stops or edits anything. Use this whenever Max asks whether the nightly ran, why the forward job did not fire, why last night's run stopped, or a session is about to investigate a scheduled task by hand. Pairs with running-guard, long-job and heartbeat-ledger.
---
# scheduled-run-forensics

## The problem
"Did the nightly run?" was answered by hand about 89 times in 5 sessions (unbuilt/UNNAMED_FOUND.md #3: 085faced
L25675-25717, 4443f5bc L338-5766, e4e41a0f L1786 for tv-forward-1h, plus a scratch `who_stopped.py`). Each
investigation took 5-10 calls - schtasks, Get-ScheduledTaskInfo, event logs, the lock, the log tail, then the
transcripts to see who touched the task. The nightly-capacity memory note says the problem is still open.
The real run on 2026-10-16 shows why one command matters: the 02:00 run of \AutotradeNightly ended
`-1073741510` = 0xC000013A (console closed / Ctrl+C), the task's limit is 8 h while refresh-cache needs about 15 h,
the task is interactive-only, and the TaskScheduler history log is DISABLED, so no start/stop events exist at all.

## Procedure
1. Run the tool with the task name and a window (`--hours 36` around the slot). Add `--needs-hours` from the
   job's measured duration, `--log` for the run log, `--lock` for its lock file, `--transcripts` for the
   projects transcript folder (it streams every *.jsonl, subagents included).
2. Read the VERDICT, then every reason line: decoded result, CAPACITY, WakeToRun / StartWhenAvailable /
   interactive-only, sleep or crash events inside the window, the lock age, and the transcript calls that ran
   `schtasks /end|/change|/create|/delete` or `*-ScheduledTask` on this task.
3. If history is DISABLED, say so in the report; turning it on (`wevtutil sl ... /e:true`) is a write and is
   Max's call - the tool's guard refuses it.
4. Fixes (time limit, hidden window, wake) are changes to the task: hand them to running-guard / Max; this
   skill only diagnoses.

## Tool
```
python run_forensics.py AutotradeNightly --hours 36 --needs-hours 15 --log RUN_LOG.txt
  scheduled-run-forensics: AutotradeNightly  window 2026-10-14 21:00Z .. 2026-10-16 09:00Z
    VERDICT RAN-FAILED
    decoded result: CTRL-C-OR-CONSOLE-CLOSED (0xC000013A)
    - CAPACITY: the job needs about 15 h but the time limit is 8 h - it will be stopped every run
    - TaskScheduler/Operational history is DISABLED: no start/stop/timeout events exist to read ...
    power 2026-10-15T13:22:30 UNEXPECTED-SHUTDOWN
python run_forensics.py "\Autotrade\tv-forward-1h" --transcripts C:\Users\Max\.claude\projects\C--Users-Max
python run_forensics.py TASK --dump-facts f.json ; python run_forensics.py --facts f.json   # diagnose offline
python run_forensics.py --selftest        # 24 PASS lines, SELFTEST OK
```
Exit 0 RAN-OK or RUNNING, 1 any other verdict, 2 bad args. Read-only by construction: `_ro()` passes only
`schtasks /query ...` and `wevtutil qe|gl ...`; the selftest proves it refuses /run, /end, /create, /change,
/delete, `wevtutil sl` and any other program.

## Proof
Selftest 24/24. Planted 9, caught 9 (guard lets `/query ... /run` through - first run SURVIVED, the guard case
was added; guard lets `wevtutil sl`; signed result not masked; window check inverted; capacity check off; power
provider ignored so any event id 1 counts as a wake; scheduler events not filtered by task; a `/query` counted
as a task change; ISO duration ignores days).

## Provenance
skill-foundry dry run 2026-10-16: `scheduled-run-forensics: PASSES ALL GATES (dry run - nothing created)` (top
finder hit event-scheduler norm 0.33). [REAL: unbuilt/UNNAMED_FOUND.md #3 - about 89 commands in 5 sessions]

Pairs with running-guard, long-job, heartbeat-ledger, transcript-grep, windows-gotchas.
