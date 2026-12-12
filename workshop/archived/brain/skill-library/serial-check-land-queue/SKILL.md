---
name: serial-check-land-queue
description: One queue for "check projects P1..Pn one at a time, then land each one whose check passed" on the 4 GB PC - wait until no other heavy check runs (python processes running checklog, pytest, check_all ...), run each project's check to a log, call it PASSED only with exit 0 AND the CHECK PASSED line, land only those (named files committed, project pushed, root fetched and fast-forwarded because other instances push root main, pointer added BY NAME and committed alone, a rejected push redone on top once), refuse with LAND_BLOCKED when a peer pushed the project or moved its pointer, and keep a resumable state file. Use this whenever two or more project checks are waiting, Max says "run X's check then land it", "check these together", "land when green", a check must wait for another instance's job, a peer must be told to hold its suites, or you are about to write a wait-then-check script by hand. Companion to land-a-change (one landing, land.py), chain-the-queue (the pattern) and long-job (waiting and ETAs).
---

# serial-check-land-queue

From session beadd1d3 (2026-10-17..19): chains of checks run by hand - tv-lens 3 min, tv-blend 12-26 min,
tv-forge 73 min - with hand-written waiters like scratchpad\nightly\wait_then_check.ps1 (poll
`Get-CimInstance Win32_Process` for `tv_core\.checklog|lens\.check|run_experiments` every 30 s, then
`.\check.bat *>> log`). Max's order (sent 3 times): "Run tv-blend's full check once for GT40 and ask together".
Other instances push root main meanwhile ("The other instance has added two plan commits (aa56ca8, 313da7c)"),
and one landing went around the land tool's dirty-tree refusal: "revert it and land it properly".

## Procedure

1. Batch first (long-check-economy): one queue item per project, every waiting change for it in `files`, the
   commit message in a file. Run long-check-economy's cheap gates before queueing.
2. `plan` the queue and read it: own-repo projects get a commit + push + root pointer; root folders such as
   tv-lens and tv-forge get their named files committed in the root.
3. `run ... --go` in the background (it waits politely, so it can be started while another check runs). Watch
   the log lines; the state file says PASSED / FAILED / NO_PASS_LINE / LANDED / LAND_BLOCKED per project.
4. LAND_BLOCKED stops the queue with nothing half-pushed in the root: integrate the peer's commits, re-check,
   rerun the same queue (LANDED items are skipped).
5. Cross-session hold (2026-10-22, session max-24, L5987/L6163). The busy probe only sees processes that are
   already running; a peer about to start its own suite cannot see your queue. Before `--go`, message every live
   session (ListAgents): "<me>: starting <projects> checks now (about <N> min, queue <file>). Please hold your own
   full suites until I report done." When the queue ends: "<me>: done, the machine is yours for full suites.
   Landed: <project> <sha> (<check result>), root <sha>; <what to pull>." When a peer asks you to hold, do not
   start `--go` until its done message. Exact templates: peer-handoff rule 11 (D, E, F).

## The tool

```
python check_queue.py plan QUEUE.json
python check_queue.py run QUEUE.json --state STATE.json --log-dir DIR --go     # without --go: dry
python check_queue.py --selftest                                               # 14 checks
```
QUEUE.json: `{"root": "C:/Autotrade", "poll_seconds": 30, "busy_pattern": "...", "items": [{"project":
"tv-blend", "files": ["tv_blend/ask.py"], "msg_file": "msg.txt", "check": ["cmd", "/c", "check.bat"],
"pass_regex": "CHECK PASSED", "land": true}]}`. Pure stdlib + git. Busy detection uses PowerShell
`Get-CimInstance Win32_Process` (python* processes) and skips its own pid; `busy_cmd` overrides it.

Selftest (2026-10-19): `[serial-check-land-queue] selftest 14/14 PASS`, on temp git repos (bare "origin"s, a real
submodule) with fake checks - it never runs a project check. It waits 2 polls for a fake pytest process, lands a
passing submodule (project remote and root pointer agree), commits a plain root folder with its message, keeps a
FAILED and a NO_PASS_LINE project uncommitted, keeps both peer root commits (one pushed before, one pushed
between our commit and our push), leaves an unrelated dirty file and a file another session STAGED out of our
commits, skips LANDED items on rerun, and blocks (exit 3, nothing pushed) when a peer pushed the project.

Real-data receipt (2026-10-19, dry; no check started):
```
1. check tv-lens (cmd /c check.bat) -> nothing to commit (not its own repo)
2. check tv-blend (check.bat) -> land tv_blend/ask.py, tests/test_ask.py + root pointer
3. check tv-forge (check.bat) -> no landing
busy now: 2 heavy process(es)
  8040 python  -m tv_core.checklog tv-screener screener
  7780 C:\Users\Max\AppData\Local\Programs\Python\Python313\python.exe -m pytest -q -rsxX -p no:cacheprovider tests
```
The probe saw the tv-screener check that was running at that moment, so a `--go` run would have waited.

## Uses and limits

- It runs whatever `check` says; on this PC that is `cmd /c check.bat` in the project folder (the bare
  `check.bat` is not found in Claude shells). For check_all, clear NoDefaultCurrentDirectoryInExePath first.
- A rejected root push is redone once (soft reset of OUR one commit, fast-forward, same commit again); a
  second rejection, or more than our commit ahead, is LAND_BLOCKED, never a rebase or force.
- It does not re-check after a fast-forward brings in other projects' changes; only the project's own upstream
  and pointer are guarded. If the root fast-forward touches files the check depended on, re-check by hand.
- It does not take tv_core's writer pen; when the pen rule applies, claim it before `--go` (land-a-change).
- No tests.json union or conflict handling: for a scratch-clone landing use land-a-change's land.py.
