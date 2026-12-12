---
name: toctou-append-audit
description: Find check-then-append races on append-only chains and registries (read "no SIGNAL for this bar yet", then append, with no lock around both), lock files a crash leaves held forever, and processes killed by name pattern - an AST scan plus a ready N-process append test that proves a chain stays whole under parallel writers. Use this whenever code checks a chain, registry, ledger or file and then appends to it, when adding a lock file or a stop/kill command, when two schedulers or sessions can run the same job, after a duplicated or missing seq, and before trusting any "only once" guarantee (holdout looks, grants, seals).
---
# toctou-append-audit

## The problem
A forked or double-spent holdout chain is unrecoverable evidence damage. Mined 2026-10-16 (layer 4, candidate #52),
7 entries in 5 projects:
- tv-forge E42: `forward.tick` checked and then appended outside the chain lock - two ticks sealed two SIGNALs for
  one bar; the same flaw held for GRANT, OUTCOME and RENEW (fixed with `append_if`). E43: two runners registered
  CAMPAIGN and both spent the holdout look. E64: `pkill -f` matched its own shell.
- tv-ledger E3: no lock, the chain forked. tv-screener E53: the nightly lock was never released after a crash.
- tv-core E13: a delete-pending lock on Windows lost 29 of 100 appends. tv-forward E1: a raced pip install.
code-kaleidoscope's `race` lens catches exists()-then-write of the same path; this skill adds read-then-append on
stores, lock lifecycle, kill-by-pattern, and the dynamic N-process test.

## Procedure
1. `scan` the package. For each T-READ-APPEND, read the function and its callers: is the whole read+append inside
   the chain's lock (or the writer pen) somewhere up the stack? If not, and two processes can run it (a scheduled
   task plus a manual run, two sessions), it is REAL: move the check into `append_if` / `append_unless`, or hold
   the lock around both.
2. For T-LOCK-LEAK / T-LOCK-STALE: release in `finally`, and write the holder's pid + time into the lock so the next
   run can tell a dead holder (and say how to recover, as tv-core's mutate does).
3. T-PKILL: record the pid when starting a process; kill that pid only.
4. Prove a fix with the template: `template --append pkg.mod:fn --read pkg.mod:fn > tests/test_parallel_append.py`,
   adapt the two adapters, run it 3 times. Red before the fix, green after (plant-the-bug).

## The tool
```
python toctou_scan.py scan tv-forward tv-forge/forge          # T-READ-APPEND / T-LOCK-LEAK / T-LOCK-STALE / T-PKILL
python toctou_scan.py template --append toy:append_locked --read toy:read --procs 8 --each 25 > test_parallel.py
python toctou_scan.py --selftest                              # 7 PASS lines, SELFTEST PASS
```
The template runs under pytest or as `python test_parallel.py` (prints PARALLEL APPEND OK). The append function
takes (path, record); the read function returns the records with a `seq`.

## First real runs (2026-10-16, read-only)
- Template on an unlocked read-then-append toy, 8 processes x 25: red 3 runs of 3 (192, 194, 196 of 200 records).
  The locked twin is green - after it learned to retry on PermissionError: on Windows a just-unlinked lock file is
  "delete pending" (tv-core E13's exact trap), and the first locked toy crashed a worker on it.
- `scan` over tv-core, tv-forge, tv-screener, tv-ledger, tv-forward, tv-harvest, tv-lens: 26 findings, all
  T-READ-APPEND (12 tv-forge, 5 tv-core, 5 tv-screener, 2 tv-harvest, 1 tv-forward, 1 tv-lens); no pkill. Worth reading first: `tv-forward/forward/schedule.py tick()` reads `ch.entries()`, skips
  when the bar is "already-ran", else appends the tick NOTE and runs the screener - the E42 shape, with no lock in
  schedule.py (REAL only if two ticks can overlap; the Task Scheduler's single-instance setting decides). Most
  tv-forge findings run under the conductor's pen: read the caller before calling them bugs.
- Two draft false alarms taught guards: `open(out, "x")` meaning "never overwrite" (tv-screener capture.py) is not
  a lock unless the path says lock; an `_acquire()` that returns the lock leaves release to its caller.

## Proof the selftest can fail
Planted 6, caught 6 (with-lock ignored; append_if treated as a plain append; release accepted outside finally;
pkill not matched; list.append treated as a store append; stale-lock check switched off).

Pairs with code-kaleidoscope (race lens), chain-fork-guard, writer-pen, check-under-concurrent-writers,
windows-gotchas (delete-pending) and plant-the-bug.
