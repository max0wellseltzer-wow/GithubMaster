---
name: long-job
description: How to start, watch and stop any job that will run longer than a few minutes (cache builds, downloads, big test runs) on Max's 3.9 GB PC without ever wondering "is it stuck?". Use before starting a heavy job, before arming a Monitor (timeout_ms, a number), whenever a job has been quiet for a while, or when Max asks what is running - and to tell a slow job from a stuck one in under a minute (is_stuck.py CPU-seconds delta via PowerShell Get-Process, the pytest -v test running now, one py-spy stack sample; MOVING, STALLED, DEAD or UNKNOWN, never kills) when a test run has been silent too long, is it stuck, what is the hold up, we good, a Monitor reports STALLED; to wait on a final line for check_all, pytest or any background job without foreground sleep loops when a wait loop returned immediately, without waking early on CHECK_ALL PASSED quoted in output (waitline.py, regex anchored to the final line, UTF-16 PowerShell logs, re-arm after Monitor's 30-minute expiry, arm a Monitor for CHECK_ALL PASSED or FAILED); and to predict how long will check_all take, an ETA from the registry history (shared/registry.chain.jsonl) and tests.json counts scaled by heavy jobs, flagging a run past its p90 as OVERDUE (check_eta.py) - how long, instead of guessing "about an hour".
---

# long-job

Born from this session: about 28 moments of "is it stuck?" (a 39-minute cache pass nobody could see into) and 30 memory incidents.

## The Monitor rule (read this first)
- The Monitor key is `timeout_ms`, and its value is a NUMBER: `"timeout_ms": 1800000`. A key named `timeout`, or a
  string value, is silently ignored and the Monitor expires after 5 minutes with no events.
  Right (L1631): `{"command": "... until [ -f \"$f\" ]; do sleep 5; done; echo \"set.json ready\"", "timeout_ms": 1800000}`
  Wrong (L5438): `{"command": "until [ -s /tmp/t199_base.txt ]; do sleep 20; done; cat /tmp/t199_base.txt", "timeout": "2400000"}`
  -> reply "Monitor started (task b3zrrqaap, expires in 5m ...)". Read the reply: if it says 5m, you used the wrong key.
- A Bash command started with `run_in_background: true` already notifies you when it exits. Do not also arm a Monitor
  on it; Monitor is for watching a condition or a file you did not start in the background.
- Foreground `sleep N; ...` is blocked (L3040). Wait with a background command or a Monitor until-loop.

## Before starting
0. Heavy audit or bench? Time a small n first (`--limit 5`) and scale; 2026-10-21 a fairness audit ran 20+ min and never
   finished, the timed fast version did 113 tasks in 52 s (L3361/L3393).
1. `python tools/jobs.py` - one screen: every python job MOVING or IDLE, free memory, newest cache write. If it says WAIT, lower
   `--workers`, or wait. Two heavy jobs plus Claude plus a browser is too many on this machine.
2. Pick a name. Receipts use it: `python tools/receipt.py <name> -- <command>`.
3. Run it with `run_in_background`, so you are woken when it ends. Do not write `until ls ...; do sleep` waiters.

## While it runs
- Do NOT poll on a timer. Check `python tools/jobs.py` when you have a reason (a long quiet, a question from Max).
- A job is judged by CPU movement and by what it writes, not by silence. MOVING with no writes yet can be normal (a
  cache refresh checks thousands of up-to-date stocks before it reaches new ones). IDLE for two checks in a row is stuck.
- Say what you are waiting for and how to see it ("`tools/jobs.py`; the receipt appears when it ends").

## Stopping
- Stop your own job with `Stop-Process -Id <pid>` (PowerShell). SQLite writes are atomic, so a stopped cache build is safe to
  restart; it skips what is current.
- Never stop a job you did not start (the other session's replay, the download) without telling Max.

## After
- Cite the receipt id for every number you report. A job that was killed is reported as killed.

## The tool (ships with this skill)
```
python job_pulse.py --state job.pulse.json <progress file> [<cache file> ...]   # MOVING / IDLE / STUCK
python job_pulse.py --selftest
```
A portable, file-only pulse: each check records the size and mtime of what the job writes; a change (or a write in the last
60 s) is MOVING, no change is IDLE, IDLE on two checks in a row is STUCK, and no file yet is NOTHING YET. Run it when you have
a reason, not on a timer. In C:\Autotrade, `tools/jobs.py` (CPU movement, free memory, newest cache write) remains the in-repo option.

## How long will it take (merged from check-eta-from-history)
2026-10-15: tv-forge was guessed at about 25 min and took 1h49m of pytest; Max asked "we good?" and "What is the hold up?".
The registry already held the measurements. Registry RUN records (tv_core.checklog) are stamped when a project's check
ENDS and have no duration field, so `check_eta.py` takes the gap from the previous record as an upper-bound duration and
drops gaps over `--max-gap` (idle).
1. Before a check: `python check_eta.py C:\Autotrade\shared\registry.chain.jsonl <projects> --root C:\Autotrade --heavy N`
   (N = other heavy jobs, from `tools/jobs.py`). Quote the ETA WITH its basis line and the p90.
2. While it runs, when asked: rerun with `--elapsed <minutes>` -> "within p90" or OVERDUE (exit 3). OVERDUE is a reason
   to look (is_stuck.py below), not to kill. Afterwards report the real time and correct the estimate out loud.
```
python check_eta.py <registry.chain.jsonl> [project ...] [--root DIR] [--heavy N] [--per-job 0.5] [--elapsed MIN] [--max-gap 180]
  tv-forge: n=1 median 1h53m p90 1h53m | tests now 689 | ETA 1h53m [9.86 s/test x 689 tests x 1.00]
  TOTAL ETA 3h24m for 10 project(s) run one after another          (real run 2026-10-16, check_all's 10)
python check_eta.py --selftest                                      # 12 PASS, synthetic registry
```
ETA = median s/test x tests now x (1 + per-job x heavy); the 0.5 per-job slowdown is an assumption printed every run.
Few samples (n=1) = weak estimate: say n. Planted 5, caught 5.

## Is it stuck or slow (merged from stuck-or-slow)
2026-10-15: tv-forge's pytest ran 54 min on 37 CPU-min; one py-spy sample showed it in test_holdouts_v2 - slow, not stuck.
A Monitor's "STALLED" in a -q log cleared by itself each time: silence is not a stall.
1. Find the worker pid (the python running pytest, not the .bat): `Get-Process python | Select-Object Id,CPU,StartTime`.
2. `python is_stuck.py <pid> --log check.log --interval 15`. MOVING -> slow; say which test and the CPU rate.
3. STALLED or UNKNOWN -> one stack sample before deciding (a lock or network wait is STALLED on CPU). py-spy is kept out
   of the project: `python -m pip install --target <scratchpad>\pyspy py-spy==0.4.1` once, then
   `python is_stuck.py <pid> --py-spy <scratchpad>\pyspy\bin\py-spy.exe` (one `py-spy dump`).
4. DEAD -> process gone; read the log's end. Never stop a job from here (see Stopping; a peer's job, ask first).
```
python is_stuck.py PID [--log pytest.log] [--interval 15] [--min-cpu 0.5] [--py-spy PATH]
  MOVING exit 0 | STALLED exit 3 | DEAD exit 4 | UNKNOWN (no CPU method, said so) exit 5; prints "test: RUNNING <id>"
python is_stuck.py --selftest      # 12 PASS, about 30 s, one real child at a time
```
CPU source in order: PowerShell Get-Process TotalProcessorTime.Ticks, /proc/<pid>/stat, `ps -o cputime=`; the method is
printed. A growing log counts as MOVING even at flat CPU. Planted 5, caught 5.

## Waiting on the final line (merged from wait-on-final-line)
2026-10-15: twelve foreground `until grep ...; sleep 10` loops returned at once (foreground sleep is blocked here); a
waiter woke early on "CHECK_ALL PASSED" quoted inside test output; Monitors expired at 30 min 7+ times; and PowerShell's
Tee-Object / Out-File / `>` write UTF-16 LE, which grep never matches.
1. Know the real final line; the regex covers BOTH terminal states and starts with `^`: `^CHECK_ALL (PASSED|FAILED)`.
2. One notification: a Bash call with `run_in_background: true`, never foreground -
   `python waitline.py check.log "^CHECK_ALL (PASSED|FAILED)" --interval 20 --timeout 14400` (UTF-16 safe).
3. Progress events: Monitor with `timeout_ms: 1800000` running
   `python waitline.py check.log "^CHECK_ALL (PASSED|FAILED)" --also "^=== |Traceback|error" --timeout 1750`.
   Exit 4 = expired without a verdict: re-arm at once (check the job with is_stuck.py, not by guessing).
4. When it fires, read the log's last lines yourself before saying PASSED. While waiting, keep working (chain-the-queue).
```
python waitline.py LOG "^REGEX" --once     # exit 0 + final line if it matches now, 1 not yet, 2 unanchored regex
python waitline.py LOG "^REGEX" [--interval 20] [--timeout 1750] [--settle 5] [--also "^=== "]   # 0 | 4 timeout | 3 no log
python waitline.py --selftest              # 12 PASS
```
Only the last non-empty line counts, and it must stay unchanged for --settle seconds. Planted 6, caught 6.

## Scars
- 2026-10-21 (L2960 -> L3009): Monitor armed with `"timeout": "1800000"`; it expired after 5 min with no events. Same
  mistake again at L3267 and three times around L5438 (2026-10-22). The key is `timeout_ms`, a number.
- 2026-10-21 (L3040): `sleep 60; tasklist ...` blocked. Use a Monitor until-loop or a background command.
- 2026-10-21 (L3350): `pgrep` is unreliable in Git Bash on Windows; find the process with `tasklist` or
  `wmic process where "name='python.exe'" get ProcessId,CommandLine`, or PowerShell `Get-Process`.
- 2026-10-24 (L11875): a long run piped through `tail -4` lost the failure list and had to be rerun (13 min). Save the
  FULL output to a file (`> run.txt 2>&1`) and read the tail from the file.
