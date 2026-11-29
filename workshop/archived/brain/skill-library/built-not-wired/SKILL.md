---
name: built-not-wired
description: For every built component - hook script, scheduled job, CLI, skill - print BUILT / INSTALLED / SCHEDULED / RAN with the proof (the settings.json hook command, the schtasks row and its last run and result, a fresh log line) and a verdict WIRED / BUILT-NOT-WIRED / NOT-RUN / MISSING, so a status report can never say "done" when only the file exists. Ships wired.py. Use this whenever Max asks "is it done?", "is it running?", "why is X built but not installed?", before any status report or receipt that says a component works, and after building a hook or job.
---
# built-not-wired

## The problem
e4e41a0f 10-10T07:13: "WHY IS GUARD BUILT but not installed?", then 07:35-07:38 "This has been so disheartening" -
the angriest exchange in the record. The memory note autotrade-ground-truth had to be written to say what really
runs ("only the hourly job runs, 0 cards ever locked"). vestigial finds code nobody calls; this finds code nobody
wired. A run on 2026-10-16 (`--schtasks-live`) showed AutotradeNightly scheduled but last run 10-14 02:00 with
result 267014 (not 0) - NOT-RUN - and the hourly tv-forward task last run 10-10 03:02: both "built and scheduled"
facts that a report would otherwise call working.

## Procedure
1. List the components the report talks about in a JSON file (name, kind, path, task, log, match), or use
   `--hooks-dir` for every hook script in a folder.
2. `python wired.py --components C.json --settings C:\Autotrade\.claude\settings.json --settings C:\Users\Max\.claude\settings.json --schtasks-live --days 2`
   (give BOTH settings files: a hook installed in the user settings counts).
3. Quote the verdict lines in the report as they are. WIRED-RUN-UNPROVEN means wired but nothing given proves a run:
   give a `log` glob or say "run not proven".
4. BUILT-NOT-WIRED: say so plainly in the report. Installing a hook or a scheduled task is Max's call (hook-preflight,
   then max-inbox for the steps); never install it silently.
5. NOT-RUN: read the last result (for example 267014 = the task was ended) before claiming the job works.

## Usage
```
python wired.py --components comps.json --schtasks-live --hooks-dir C:\Autotrade\tv-guard\hooks --settings C:\Autotrade\.claude\settings.json
NOT-RUN                                  job   nightly
    yes BUILT     C:\Autotrade\tools\nightly.py
    yes SCHEDULED task \AutotradeNightly runs: ...python.exe tools\nightly.py
    NO  RAN       task last ran 10/14/2026 2:00:00 AM result 267014
BUILT-NOT-WIRED (INSTALLED missing)      hook  pre
    NO  INSTALLED no hook command in the settings files names pre.py
1 of 3 WIRED                                                                    # exit 1
python wired.py --selftest
```
`--schtasks FILE` reads saved `schtasks /query /fo csv /v` output; `--skills-root` for skills; `--json`. Exit 0 all
wired, 1 otherwise, 2 bad args. Reads only.

## Proof
`--selftest`: 10 checks (installed hook with a fresh log, hook missing from settings, a job wired by its task's last
run, a task that runs another script = SCHEDULED?, a 40-day-old log = NOT-RUN, a task last run 15 days ago,
run-unproven, MISSING, skills root, discovery + exit codes). Planted 6, caught 5 on the first run; the survivor
(task run time not checked against --days) got the 15-days test and the rerun caught 6 of 6.

Pairs with vestigial (unused code), hook-preflight, receipt-report, tree-status, long-job, max-inbox.
