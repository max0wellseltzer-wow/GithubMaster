---
name: heartbeat-ledger
description: Account for any scheduled job against the time grid it DECLARES (period, anchor, on-time tolerance) - from its run timestamps report ticks, on time, late, the longest on-time streak and EVERY missing slot (interior gaps and trailing slots already due), in one walk of the expected grid, and refuse the whole report on a duplicate tick, an early run, an off-grid slot or mixed grids for one job. Use this whenever Max asks whether the hourly or nightly job actually ran, how many ticks were missed or late, for a forward-test or scheduler health line, before trusting a forward record built from scheduled ticks, or when a job "seems to have stopped". Pairs with pulsar-timing (which FITS an unknown period) and built-not-wired.
---
# heartbeat-ledger

## The problem
A scheduled job's record shows what ran; it never shows what did not. On 2026-10-09 a code-cage eval in a clone
(rescued 2026-10-16 from scratch e4e41a0f/forward_health) built `python -m forward health`: per forward config,
ticks, on time (<= 1200 s after the bar closed), late, longest on-time run and every missing hour - and it caught
10 of 10 planted mutants. It was never landed. Its lessons, kept here:
- walk the EXPECTED grid, not the records - "missing" and "streak" become one walk, and a 1d job is walked daily
  (walking it hourly shows 23 phantom misses a day);
- a slot is due once a later slot ticked or its on-time window closed at `now` (a trailing gap is the one only this
  report shows - the record has no entry to look at);
- impossible states (duplicate, early, off-grid, mixed grid) REFUSE the report (exit 2) rather than being counted.
Difference from pulsar-timing, in one line: pulsar-timing FITS a period to one job's timestamps and reads
residuals; heartbeat-ledger takes the DECLARED grid as the contract, accounts every slot across many jobs in one
file, gives the longest on-time streak, and refuses duplicate / early / off-grid / mixed-grid input.

## Procedure
1. Write down the grid the job claims: period, anchor (one real slot time), tolerance (how late is still on time).
   The tolerance is a judgment - print it with every report.
2. Feed the run records: a text file of timestamps, or the job's JSONL with `--run-field` (and `--slot-field`
   when the job records which slot it served - that enables the early and off-grid refusals).
3. Pass `--now` when reproducing a past report; otherwise the clock is read once, in the shell.
4. Read: exit 0 clean, 1 late/missing (each MISSING slot listed - each is a cadence duty), 2 REFUSED: audit the
   record before quoting any figure.

## Tool
```
python heartbeat_ledger.py runs.txt --period 1h --tolerance 20m [--anchor 2026-10-09T00:00Z] [--now ISO] [--json]
  heartbeat ledger as of 2026-10-09T08:48:00Z; on time = run <= 1200s after its slot
  job (every 3600s): 6 ticks since 2026-10-09T00:00:00Z, 5 on time, 1 late, longest on-time streak 2, 1 missing
    MISSING 2026-10-09T02:00:00Z
    LATE    2026-10-09T04:00:00Z (+1500s)
python heartbeat_ledger.py chain.jsonl --run-field note_utc --slot-field bar_utc --job-field config --period-field timeframe --tolerance 1200
python heartbeat_ledger.py --selftest     # 14 PASS lines, SELFTEST OK
```
Rows of another kind in the same log (no run field) are skipped. CRLF-safe. Read-only.

## Proof
Selftest 14/14. Planted 10, caught 10 (tolerance `<=`->`<`, due `<`->`<=`, streak not reset, trailing gap dropped,
early check loosened, off-grid / duplicate / mixed-grid checks removed, per-job period ignored, foreign rows read).

## Provenance
skill-foundry dry run 2026-10-16: `heartbeat-ledger: PASSES ALL GATES (dry run - nothing created)` (top finder hit
declared-count norm 0.18). Source [REAL: skills_archive/2026-10-16_rescued_from_scratch/e4e41a0f/forward_health].

Pairs with pulsar-timing, built-not-wired, long-job, forward-score.
