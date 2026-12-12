---
name: feed-revision-rate
description: Measure how a data feed revises its bars over time - from 2 or more snapshots of the newest bars of one feed, each with its fetch time, tabulate by the bar's age at fetch (OPEN, 0, 1, 2 ... bars after close) how many bars changed by the next snapshot, the change rate, the largest relative change and in which column, plus removed bars and the SETTLE AGE after which no bar ever changed (or NOT SETTLED / UNKNOWN). Use this whenever Max asks whether a feed revises closed bars, how long to wait before scoring or comparing a bar, how to set a feed's safe lag, or why two fetches of the same bars disagree. Pairs with data-hygiene (revision_window.py compares one pair for the deepest change; this adds the rate by age across many fetches).
---
# feed-revision-rate

## The problem
TradingView revises recent bars; exchanges (per the 10-09 study) did not. The evidence came from one-off scripts:
e4e41a0f `tools/which_feed_revises.py` (three OKX snapshots and a TradingView export, pairwise "bars differing") and
a77daacc `n1/revisions.py`, which found that only bars still OPEN at fetch changed - close up to 2.2%, volume up to
794% - and no closed bar changed on Kraken or OKX at any age (deep mine D, 2026-10-16). Each answered "did it change"
for one pair; nobody measured the RATE by age, which is what a safe lag needs. data-hygiene's revision_window.py
reports the deepest change of one pair; this tool tabulates many fetches by age at fetch.

## Procedure
1. Keep the newest K bars of fetches you already make (no new pulls; D74(c) bans scripted Kraken pulls) with the
   fetch time, e.g. `snap_0429Z.csv@2026-10-09T04:29Z`.
2. Run with the feed's bar size. Read the OPEN row separately: open bars changing is normal, not a revision.
3. SETTLE AGE N: score or compare only bars at least N bars past close (add a margin). NOT SETTLED: the oldest
   observed age still changed - take older snapshots. UNKNOWN: too few observations (`--min-obs`, default 10).
4. Write the measured settle age, with its date and n, beside the feed (data-hygiene rule 8).

## Tool
```
python revision_rate.py --bar 1h a.csv@2026-10-09T04:29Z b.csv@2026-10-09T05:41Z c.csv@2026-10-09T09:10Z
     age    obs  changed    rate  max change
    OPEN      2        2  100.0%  33.3% (volume)
       0     40        0    0.0%  -
  removed bars: 0
  SETTLE AGE: 0 bar(s) after close = 0 h (no bar this old or older changed)
python revision_rate.py --selftest      # 13 PASS lines
```
Exit 0 settled, 1 NOT SETTLED / UNKNOWN, 2 bad input. CSV: one time column (bar OPEN time, ISO or epoch s/ms) plus
numeric columns; CRLF and BOM are fine.

## Proof
Selftest 13/13. Planted 10, caught 9 on the first round; the miss was real (the reported max change was the last
change, not the largest) - test added; second round planted 10, caught 10.

## Provenance
skill-foundry dry run 2026-10-16: `feed-revision-rate: PASSES ALL GATES (dry run - nothing created)` (top finder
hit schema-contract norm 0.22). Sources [REAL: e4e41a0f/tools/which_feed_revises.py; deep mine D section 1 item 4].

Pairs with data-hygiene, second-source, heartbeat-ledger.
