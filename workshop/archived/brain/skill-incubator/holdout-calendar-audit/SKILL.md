---
name: holdout-calendar-audit
description: Audit whether the bars that SELECT a row, template or parameter reappear in the out-of-sample window that JUDGES it - per unit CLEAN or LEAKS k bars when each market is split on its own bars but judged on a pooled union-calendar window, with the overlap, the share of pooled-OOS observations that were in-sample, and the one calendar cut that fixes it; plus a planted flat-then-oscillating CSV that exposes any selection metric (trades, win_rate, profit_factor) computed over the holdout. Use whenever rows, templates or parameters are picked per market on each market's own in-sample split and then judged on a pooled or union-calendar OOS window, whenever a selection filter such as min_trades, win_rate or profit_factor may be computed over all bars, and whenever series of unequal length (crypto listings) are aligned before an IS/OOS cut (on 2026-11-07, 37 of 38 Kraken markets had in-sample weeks inside the pooled holdout, and a 1000-bar plant with zero in-sample exposure still reported 47 trades). Pairs with walk-forward-split, purge-and-embargo, pbo-overfit, correlated-null, dsr-recipe-check (the DSR double-count of finding 8) and dsr-after-trials.
---

# holdout-calendar-audit

A holdout is only out-of-sample if no bar in it helped choose what it judges. Two easy ways to break that, both found
in this repo's `wild/` on 2026-11-07 and fixed in commit 979fd041:

**1. Per-market splits, pooled judgement (review finding 7, `wild/observatory.py:86`, 3 of 3 skeptics did not
refute).** Each market was split at 70% of its OWN bars and the best row chosen by median in-sample Sharpe; the pooled
test then cut the UNION calendar at `int(0.7 * 683) = 478`. All 38 Kraken weekly series end the same week, so every
market younger than XBTUSD had in-sample weeks after the pooled cut: 37 of 38 leaked, median 95 weeks, max 113
(AAVEUSD and MANAUSD, 308 bars). UNIUSD (316 bars) ended its in-sample 95 weeks before the end while the pooled
out-of-sample started 205 weeks before it. 40% of pooled-OOS market-weeks had already voted in selection.

**2. Selection metrics over the whole series (finding 3, `wild/backtest.py:212`).** Sharpe was split into `_is` and
`_oos`, but `trades`, `win_rate`, `avg_trade` and `profit_factor` were counted over all bars, and `evolve`'s
`min_trades` filter read them. On the review's plant (`t5.py`: 700 flat bars, then oscillation) a rule with
`exposure_is 0` reported trades 47, win_rate 0.34, profit_factor 0.147: every trade was in the holdout.

What this leak cost, and what it did not prove alone: before 979fd041 the correlation-preserving shuffled null passed
35 of 440 template verdicts (8%; `wild/README.md:48-52`, ledger part 1); after it, 0 of 440 (README; the v2 log
`wild/runs/2026-11-07/address_four_limits_v2.log` holds the seeds 700-719 half, 0 of 220). But 979fd041 fixed three
things at once (`wild/observatory.py:281` names all three, the README the first two): the calendar cut (finding 7),
the DSR counting correlation twice (finding 8), and the null's own pre-listing weeks (finding 9). Fix 9 changed the
null itself, so before and after are not the same calibration, and no run separates the three. Finding 3 played no
part in that rate: `observatory.judge` picks rows by `sharpe_is_median` and never reads trades or `min_trades`
(finding 3 bit `evolve`).
So: a null that passes far above its nominal rate says the gate is broken somewhere - a calendar overlap is one
suspect to audit with this tool, not the proven cause.
*Corrected 2026-11-07, after the gate fix: the "after it, 0 of 440" above came from a gate that passed nothing, not
even a planted edge (fixed in ceee00de), so it was no calibration. On the fixed gate the same nulls pass 2 of 220
(seeds 101-120 per a comment at `wild/runs/2026-11-07/address_four_limits_v3.py` line 60) and 3 of 220 (seeds
700-719) (`wild/runs/2026-11-07/address_four_limits_v3.log`,
`observatory_weekly_38_v5_gate_fixed.txt`). A null that passes nothing says the gate is broken too.*

## The tool (ships with this skill): `holdout_calendar_audit.py`, pure stdlib, selftest 59/59

```
python holdout_calendar_audit.py calendar UNITS --unit-split 0.7|@IDX|DATE --pooled-cut 0.7|@IDX|DATE
                                         [--unit-round floor|round|ceil] [--pooled-round floor|round|ceil]
                                         [--common-end] [--step 1w] [--json]
python holdout_calendar_audit.py plant --out plant.csv [--bars 1000] [--split 0.7] [--step 1h]
python holdout_calendar_audit.py check RESULT.json [--metric NAME ...] [--live NAME ...] [--ignore NAME ...]
python holdout_calendar_audit.py --selftest
```

- `calendar`: UNITS is a CSV/JSON table (`name, bars, first, last`, any may be blank) or a run log holding an
  observatory `series bars years` block. `--unit-split` is each unit's IN-SAMPLE rule (a fraction of its own bars,
  @IDX or a date), `--pooled-cut` where the pooled OOS starts (a fraction of the union calendar, @IDX or a date).
  Both are REQUIRED, with no default (exit 2 without them): no log records how its engine split each unit, and the
  verdict judges the rules YOU give, not the engine that wrote the log. The report prints them in its header and on
  the VERDICT line. (With an assumed per-unit 0.7, the post-fix log `observatory_weekly_38_v4_after_review.txt`,
  written by an engine that cuts every market at one calendar time, read as 37 of 38 LEAK; its real rule,
  `--unit-split @478 --pooled-cut 0.7`, is CLEAN.) Times may be ISO dates, `YYYYMMDD`, a bare year, or epoch seconds
  after 1990 (ms above 1e11); a smaller number is refused as ambiguous (exit 2) rather than read as 1970. A unit
  whose `bars` disagree with its `first..last` span at `--step` (gaps, duplicates or a wrong `--step`), or that spans
  under 2 bars, is UNASSESSED; a pooled cut at or after the calendar's end is UNASSESSED (nothing to judge).
  A fraction becomes a bar count by `--unit-round` / `--pooled-round`, both `floor` by default (a plain floor of the
  float product, exactly `int()`, no epsilon): one rule for both, so a
  lone series or equal-length series split 70/30 is CLEAN at every length. Give your engine's own rounding: wild before
  979fd041 split markets with `round()` (half-to-even, `wild.backtest`) and cut the pool with `int()`, which is
  `--unit-round round --pooled-round floor`; under that pair a length leaks 1 bar exactly when `round(0.7*n) >
  int(0.7*n)`: the float product's fraction is above .5, or exactly .5 with an even round-up (half-to-even: 305 and
  1005 leak, 315 and 1015 do not; 325 is 227.4999... in floating point and does not; 330 is 230.99999999999997, so
  `int()` gives 230 and it leaks), and the report names such
  units as leaking from rounding alone (a real overlap only if the engine mixes them). Prints per unit CLEAN / LEAKS
  k bars / UNASSESSED, `k of N leak`, median and max overlap, the leaked share of pooled-OOS observations, and the
  fix: `--unit-split @CUT` (one cut for all; units starting at or after it get no in-sample and are named), or the
  later pooled cut that keeps the per-unit splits and how much holdout that costs. Bars-only units need
  `--common-end` (said, not assumed); a unit with no time is UNASSESSED.
  Exit 0 CLEAN, 1 LEAK, 2 usage (no rules, an ambiguous time), 3 UNASSESSED.
- `plant` + `check`: run your engine on the planted CSV with the same in-sample share and a rule that cannot fire on a
  constant price (e.g. `close > 102`). Any in-sample column that moves, and any unsplit selection metric that is
  nonzero, could only have read the holdout: HOLDOUT_LEAK, plus SELECTION_METRIC_SPANS_HOLDOUT when the metric has no
  `_is`/`_oos` split. A flag is PROVEN only in a record that reports in-sample exposure (`exposure_is`, or a column
  named with `--live`) and has it at 0, in that same record (a probe on an outer dict is not carried into a nested
  `rows` list: put it in each row, or the rows are SUSPECT and the verdict UNASSESSED); without that probe a moved value could be the rule trading the flat price, so
  it is SUSPECT and the verdict UNASSESSED. A record whose in-sample exposure is above 0 (the rule traded the flat
  part) is not informative and is skipped, neither flagged nor suspect: one proven record elsewhere still gives
  HOLDOUT_LEAK, otherwise such a record makes the verdict UNASSESSED. `exposure` is the probe, not a selection
  metric: an unsplit `exposure` column is read as descriptive (`--metric exposure` if you select on it). An unsplit
  column beside its `_is` sibling is a note (fine to report, never select on it); notes are judged over all records,
  so a key flagged in any row gets none, and a flag says in how many records it was proven. Reads any JSON shape: a
  flat dict, a columnar table, a list of rows, a result nested by window (`{"is": {...}, "oos": {...}}`, also
  `in_sample/train/test/holdout/...`: the inner keys are read as `<key>_is` / `<key>_oos`, so `is.exposure` is the
  probe). Lists become rows only when a metric is among them; a list beside scalar metrics that is not a metric (an
  equity curve) is a series, not rows. A non-finite value (`Infinity` from `gw/gl if gl else inf`) is never a move:
  beside a zero trade count in its window (`trades_is` 0) it is the engine's no-trade default and noted; without one
  it is SUSPECT `NON_FINITE` (UNASSESSED). A return-like metric (`total`, `total_return`, `return`, `ret`) at exactly
  1.0 is SUSPECT `MULTIPLE_AT_1` (an equity multiple at no activity, or a 100% return), never proven. A
  metric-major result (`{"trades": {"is": 0, "oos": 47}, "exposure": {...}}`) is folded the same way. PASS needs
  at least one in-vocabulary `_is` or unsplit selection metric judged in a record not live on the flat part (the
  report lists them as `judged:`); with none it is UNASSESSED, never a vacuous PASS. An out-of-vocabulary `_is`
  column that moved on the flat part (`sharpe_ratio_is` 1.4) is listed as UNJUDGED and makes the verdict UNASSESSED:
  name it with `--metric` (then judged) or `--ignore` it (not a selection input); an out-of-vocabulary unsplit column
  that moved (`total_trades` 47) is a note. Exit 0 PASS, 1 HOLDOUT_LEAK, 3 UNASSESSED (no record proves a leak, and
  the rule was live on the flat part, never traded, no in-sample exposure was reported, nothing selectable was
  judged, or an unknown in-sample column moved).

The selftest replays the 38 real bar counts under wild's own rounding (478, 37/38, 95, 113, UNIUSD, XBTUSD CLEAN), the
one-cut fix (0 of 38), the same 38 under one rounding rule (still 36 of 38, max 112: the leak is the calendar, not
rounding; LTCUSD's 1-bar leak under wild's pair is rounding-only, since `int(0.7*680)` is 475), a
single series at every length 300-1399 and equal-length series at 1001 and 1005 bars (CLEAN, no false alarm), the
1005-bar round-vs-floor case (LEAKS 1, named as rounding-only), the exact-half lengths under wild's rounding (305 and
1005 leak, 315 and 1015 CLEAN), the float edge where `0.7*n` lands just below an integer (330 leaks 1; 700 beside
400 gives pooled cut 489, leaks 1 and 91; every length 2-2999 agrees with `round(0.7n) > int(0.7n)`), the FIX naming only units that start at or after the cut (not one at cut-1), the plant
against the real `wild.backtest` output before 979fd041 (flagged on 4 metrics) and after it (PASS), and the review's
check repros: a multi-row result with no self-contradicting note, a result without `exposure_is` (UNASSESSED, not
HOLDOUT_LEAK), a split engine with a descriptive `exposure` column (PASS), `--live` naming another probe, a lone
record with `exposure_is` 0.4 (no HOLDOUT_LEAK line, UNASSESSED), and a grid with one live row and one proven row
(HOLDOUT_LEAK on trades, in 1 of 2 records). Round 2: a clean split engine with `profit_factor_is` = inf beside
`trades_is` 0 (PASS), an inf ratio with no count (SUSPECT, UNASSESSED), unsplit trades 47 beside an inf
`profit_factor` (still HOLDOUT_LEAK), `total_is` 1.0 (SUSPECT) against 0.12 (HOLDOUT_LEAK), a window-nested result
clean (PASS) and leaking (HOLDOUT_LEAK), an equity curve beside scalars (1 record) and beside a 2-row grid (2
records), and `--pooled-cut 2023` / `2023-06` read as dates. Round 3 (each red before its fix): the observatory log
with no rules given exits 2 (was 37 of 38 LEAK), the given rules on the VERDICT line, the v4 rule `@478` CLEAN,
`YYYYMMDD` and bare-year units on a real calendar (were 1-2 bar 1970 calendars called CLEAN), an epoch before 1990
refused, bars disagreeing with the span UNASSESSED (was LEAKS), a 1-bar unit UNASSESSED, a pooled cut past the end
UNASSESSED (was CLEAN), an epoch-second rule read as a time, out-of-vocabulary metrics only (UNASSESSED naming
`sharpe_ratio_is`, was PASS), a probe with no selection metric (UNASSESSED, was PASS), `--ignore`, and metric-major
nesting clean (PASS) and leaking (HOLDOUT_LEAK; both were UNASSESSED).

## What it does NOT do

- It does not read the split rule from a log or an engine: the calendar verdict judges the `--unit-split` /
  `--pooled-cut` you give. Give the wrong rule and you get the right answer to the wrong question.
- It assumes a gapless union calendar (crypto, weekly). Exchange calendars with holidays need units given by index
  or a calendar without gaps; it does not read a holiday table. A unit with `bars`, `first` and `last` that disagree
  is UNASSESSED; a unit with only `first` and `last` is trusted to have no gaps (nothing to check it against).
- A bare year is 1 Jan of that year, also as `last`: `last 2024` means 2024-01-01, not the year's end.
- It does not purge label horizons or embargo after the cut: a 10-bar forward label still straddles a clean cut. Use
  `purge-and-embargo` / `walk-forward-split` on top.
- `check` needs an in-sample liveness probe to prove a leak; an engine that reports none gets UNASSESSED, never a
  verdict. Add `exposure_is` (or name a column with `--live`).
- `check` sees only names. A metric named outside its vocabulary is ignored unless given with `--metric`; a column
  named `_is` that is really full-series is caught only because the plant makes it move. In-sample metrics must be
  0 at no activity: a return-like metric reported as an equity multiple is SUSPECT only at exactly 1.0; a multiple
  under another name (`equity_is` 1.0 given with `--metric`, or `cagr` as a multiple) is read as a move. Report
  returns, not multiples. An engine that credits cash interest or charges a fixed fee on idle capital breaks the
  same rule: its in-sample `total` moves with no trades and gets a proven HOLDOUT_LEAK. Turn those off on the plant.
- An unsplit vocabulary metric (`trades`, `sharpe`, ...) with no `_is` sibling is PRESUMED to be a selection input:
  if nonzero under a 0 probe it is a proven HOLDOUT_LEAK + SELECTION_METRIC_SPANS_HOLDOUT, even if it is really a
  holdout-only figure the engine never selects on. Name such a column with an `_oos` tag, or `--ignore` it.
- A scalar `exposure_is` beside metric columns (`{"exposure_is": 0, "trades_is": [0, 0, 5]}`) is read as record-wide
  and applied to every row as a proven probe. If the rows differ in exposure, give `exposure_is` as a column too.
- A non-finite in-sample value is not judged: an engine that writes `inf` for a real in-sample figure and reports no
  trade count gets UNASSESSED, not a verdict. Report `trades_is`.
- A window-nested result is folded only one level and only under the window names listed above (`is`, `oos`,
  `train`, `test`, ...); `full`/`all` and deeper nesting are read as separate records, which without their own probe
  are SUSPECT. A probe on an outer dict is still not carried into a nested `rows` list.
- Lists of numbers are rows only beside a known metric list (or one named with `--metric` / `--live`); a grid whose
  metric columns are all outside the vocabulary is read as one record of its scalars.
- It does not judge the selection itself (how many rows were tried, how lucky the winner is): that is `pbo-overfit`,
  `dsr-after-trials`, `dsr-recipe-check` and `correlated-null`.
