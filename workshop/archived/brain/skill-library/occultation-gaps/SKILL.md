---
name: occultation-gaps
description: Tell one shared outage apart from many separate gaps across many series on one time grid - map every observation to its grid slot (refusing off-grid times), find each series' missing slots inside its own active span, mark a slot occulted when enough of the series active at that moment are dark together, merge consecutive occulted slots into one OCCULTATION with the series it hid, and list the rest as PRIVATE gaps per series. Use this whenever Max sees bars missing for many symbols at once, asks whether a feed went down or single symbols were dropped, before backfilling or blaming a symbol, when a forward tick shows holes across a universe, or when many forward records have gaps on the same hours. Pairs with heartbeat-ledger, silence-view and feed-revision-rate.
---
# occultation-gaps

## The pitch [IMAGINED]
When the moon passes in front of a star field, many stars blink out together and come back together - one cause,
many symptoms. A star that goes dark on its own night after night is a fact about that star. An astronomer never
files the occultation as forty variable stars.

## The mechanism [REAL]
Every observation (series, time) goes to slot round((t - anchor)/period); a time further than `--tol` periods
from the grid refuses the run (a mis-gridded feed would fake gaps). A series is active from its first to its last
slot - a symbol that started late is not "missing" before it existed. A slot is occulted when at least
`--min-series` series and at least `--share` of the series ACTIVE at that slot are missing; consecutive occulted
slots merge into one event. Everything else is PRIVATE to its series. Why it matters here: the forward lane and the
screener pull many symbols per tick from one feed (TradingView revises and drops recent bars - autotrade-wiring,
2026-10-09). A feed hiccup shows up as dozens of per-symbol gaps; heartbeat-ledger accounts one job's ticks,
silence-view finds sources that went silent for good - neither groups simultaneous gaps across series into one
event, so one outage gets triaged as forty problems, or forty real delistings hide inside one outage.

Closest live skill and the difference: the metaphor gate's nearest was interval-merge (coverage 0.32) - it merges
intervals within one list; it does not decide which gaps are shared by a share of the series active at that slot.

## Procedure
1. Export the observations: `series,time` lines (CSV with optional header) or JSONL with `--series-field` and
   `--time-field`. Times may be epoch seconds or ISO.
2. Give the grid: `--period` seconds and `--anchor` (one real slot time; default the epoch).
3. Read: each OCCULTATION is one incident (fix or backfill the feed once); each PRIVATE gap belongs to its series.
   Exit 0 no gaps, 1 gaps, 2 refused.
4. Tune `--share` (default 0.5) and `--min-series` (default 2) to the universe; print them with the result.

## Tool
```
python occultation.py bars.csv --period 3600 [--anchor 2026-10-16T00:00Z] [--share 0.5] [--min-series 2] [--json]
  occultation-gaps: 1 shared outage(s), 1 private missing slot(s) across 4 series
    OCCULTATION 2026-10-16T02:00Z .. 2026-10-16T03:00Z (2 slots), 3 series dark: BTC, ETH, SOL
    PRIVATE     ETH: 2026-10-16T05:00Z (1 slots)
python occultation.py --selftest     # 10 PASS lines, SELFTEST OK
```
(Demo rows are invented.) Read-only.

## Proof
Selftest 10/10. Planted 7, caught 7 (off-grid tolerance loosened, share computed over all series instead of active
ones - survived first and earned the late-starter share case - min-series dropped, share made strict, separate
outages merged, occulted slots also listed as private, spans started at slot 0).

## Provenance
skill-foundry dry run 2026-10-16: `occultation-gaps: PASSES ALL GATES (dry run - nothing created)` (top finder hit
interval-merge norm 0.28; metaphor gate BUILD, nearest interval-merge 0.32, schema-contract 0.24).

Pairs with heartbeat-ledger, silence-view, feed-revision-rate, data-hygiene.
