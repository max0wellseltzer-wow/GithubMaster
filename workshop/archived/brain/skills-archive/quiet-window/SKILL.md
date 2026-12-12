---
name: quiet-window
description: A machine-wide quiet window keyed to the scheduler's real firings - declare firings as EVERY@OFFSET with how long each keeps the machine busy and a guard before it, then a heavy job asks "may I run N minutes now?" and gets GO, DEFER (with the wait, the start time and the firing in the way) or NEVER (N never fits), with an optional exclusive expiring lock so two heavy jobs do not stack, and every decision appended to a JSONL log that `report` totals per job. Use this whenever a cache build, full test suite, download or mutation sweep is about to start on the shared PC, whenever a scheduled tick was starved or late, or when Max asks why a job waited. Pairs with long-job, heartbeat-ledger and cron-parse.
---
# quiet-window

## The problem
The hourly forward task fires at :00 and must not be starved. In e4e41a0f (rescued 2026-10-16) `run_site.sh`
hard-coded `if minute < 20: REFUSE`, `binance_bulk._quiet_pause` had its own pause, and a tick was starved anyway
(deep mine B 4.7, issue 22). Each heavy job carried a private copy of the rule, none knew the real fire time, and no
deferral was ever recorded - so nobody could say how long jobs waited. One rule, one lock, one log.

## Procedure
1. Declare the firings once (put the flags in the job's wrapper): `--fire 1h@0m --busy 20 --guard 2`
   (bare numbers are minutes; add `--fire 1d@4h` for a daily job).
2. Before a heavy job: `quiet_window.py acquire --minutes N --job <name> --lock <file> --log <file>`.
   GO (exit 0): run, then `release`. DEFER (exit 3): wait the printed minutes (schedule the start; do not poll).
   NEVER (exit 4): split the job into pieces shorter than the free gap.
3. Read-only question (no lock): `ask`. Weekly or when a tick was late: `report --log` - waits per job.

## Tool
```
python quiet_window.py ask --minutes 30 --fire 1h@0m --busy 20 --guard 2 --log quiet.jsonl --job cache --now 2026-10-16T10:30:00Z
  DEFER 50.0 min -> start 2026-10-16T11:20:00Z (blocked by 2026-10-16T11:00:00Z)
python quiet_window.py acquire --minutes 10 --fire 1h@0m --busy 20 --guard 2 --lock quiet.lock --log quiet.jsonl --job b
  GO 10 min from 2026-10-16T10:30:00Z
python quiet_window.py release --lock quiet.lock --job b       # refuses (exit 5) if another job owns it
python quiet_window.py report --log quiet.jsonl
  a: GO 0  DEFER 1  NEVER 0  total wait 50.0 min
python quiet_window.py --selftest                               # 12 PASS lines
```
Times are UTC, firings are epoch-aligned. The lock is created with O_EXCL; an expired lock is replaced.

## Proof
Selftest 12/12. Planted 10, caught 8. The 2 misses are equivalent mutants: `<` -> `<=` in the intersect filter (the
blackout generator already stops at the window end) and `max` -> `min` when skipping blackouts (it only takes more
iterations to reach the same start). A hung selftest (horizon removed) counts as caught (60 s timeout).

## Provenance
skill-foundry dry run 2026-10-16: `quiet-window: PASSES ALL GATES (dry run - nothing created)` (top finder hit
long-job norm 0.30). Source [REAL: e4e41a0f/run_site.sh, deep mine B 4.7].

Pairs with long-job, heartbeat-ledger, cron-parse, token-bucket.
