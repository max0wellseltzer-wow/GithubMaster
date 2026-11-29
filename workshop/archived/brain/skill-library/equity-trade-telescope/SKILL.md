---
name: equity-trade-telescope
description: Reconcile a backtest engine's equity curve and position series with its own trade list, trade by trade - the static trade return side*size*(exit/entry - 1) - costs against (a) the engine's per-bar returns compounded over the holding window and (b) sum(pos x return) over it - and name the drift (COMPOUNDING_DRIFT, classed SHORT_REBALANCED_PER_BAR when a short is marked s*(c[t]/c[t-1] - 1); EXIT_BAR_DROPPED when the position is 0 on a stop/target bar whose loss it hides; POS_OUTSIDE_TRADE when the position is non-zero on a bar no trade holds, such as a look-ahead pos on the signal bar; RUIN when a trade's fixed position goes to <= 0 while it books a survivable return) with the first bar where the two part, splitting a stop-and-reverse bar between its two trades, plus built-in adversarial probes for side +1 and -1 (the probes carry no stop or target: stops/targets are checked through a --json run). Use whenever a backtest kernel, simulator or engine change touches equity marking, side handling, stops/targets, leverage or bar returns; before trusting total/CAGR/Sharpe/maxDD of any short or side-parameterised rule; and before trusting a null that scores a close-anchored held position mask against close-to-close returns (a pos decided at close t-1 scored against open-to-open returns, wild's post-fix timing null, is outside its model). An open-filling engine's own close-anchored mask gets the status POS_SPANS_UNMATCHED, not a drift: leave pos out for an (a)-only verdict. On 2026-11-07 a short round trip 100 -> 50 -> 100 booked 0 but took equity to 0.0, and a no-edge 2% stop rule beat its timing null 91% of the time. Pairs with runaway-equity-check, stop-fill-through-gap, best-trades-share, metamorphic-test and null-calibration-certificate.
---

# equity-trade-telescope

**Why.** For a long of size 1, per-bar returns c[t]/c[t-1] - 1 telescope: their product over a trade is exit/entry.
For anything else (a short, a fractional or levered side) they do not, and an engine that marks that way reports
equity that contradicts its own trade list. A long-only conservation check cannot see it. Both of these were real in
`wild/` on 2026-11-07 (PR #110 review, `review_confirmed.json`; fixed in 979fd041, tests in
`wild/tests/test_review_engine.py`):

- **Short equity compounded per bar** (`wild/kernels.py:313`). Shorts were marked s*(c[t]/mark - 1) with mark reset
  every bar, i.e. a short resized to the whole equity each close. Short at 100, price 50, back to 100, exit 100: the
  trade booked 0, equity went to **0.0** (t1.py). 100 -> 80 -> 100 gave 1.2 x 0.75 = 0.9. On golden:BTC:1h a short
  sma(50) Rule (24 trades) showed equity **0.99283** while its own trades compounded to **0.98520** (t2.py). So
  total/CAGR/Sharpe/maxDD of every short Rule (evo short genomes, side=P('side',[1,-1])) disagreed with its trades,
  and integrate.py's I3 check passed because it only ran a long.
- **The stop bar dropped from the position series** (`wild/fire.py:113`). pos[t] = side only if held through close t,
  so on the bar the stop was hit pos = 0. The timing null scored dot(pos, close-to-close return): the real P&L left
  out exactly the bars that fell through the stop, and a no-edge random-entry rule with a 2% stop got P(p < 0.05) =
  **0.907** against **0.047** with no stop (timing.py, 300 worlds). Fixed by rotating the position decided before
  each bar; the timing-null certificate was re-issued with Rule worlds (stop, bracket, short with stop).

**How.** For each trade the tool rebuilds the value of a FIXED position since entry, V(p) = 1 + s*(p/entry - 1)
(the marking whose bar returns compound to the booked trade, with ruin absorbing at 0), and walks the window bar by
bar beside the engine's returns. The first bar where the cumulative products part is reported, and if the engine's bar
returns equal s*(px/prev - 1) on every bar the drift is classed REBALANCED_PER_BAR (short or levered). Separately it
sums pos[t]*R[t] (R = the series your null pairs with pos, default close-to-close) against the trade's own legs
entry -> closes -> exit; a zero position on a stop/target exit bar whose leg lost money is EXIT_BAR_DROPPED. If the
only disagreement is the open-fill gap legs - pos[e] = s with R[e] close-to-close on an entry filled at open[e], and
pos[x] = 0 on a signal exit filled at open[x] - that is the status POS_SPANS_UNMATCHED: a close-anchored mask cannot
score those spans, so (b) is unchecked (not passed, not failed) and (a) still stands. Bars with
a return but no trade are RETURN_OUTSIDE_TRADE; bars with a non-zero pos but no trade are POS_OUTSIDE_TRADE (the
per-trade (b) never reads them, yet the null scores them), and `dot_all` = dot(pos,R) over every bar is reported
beside the per-side, in-window dot. The rebalanced kind is SHORT_REBALANCED_PER_BAR for a short and
LEVERED_REBALANCED_PER_BAR for any long of size != 1, a fractional 0.5 included (only a long of size 1 telescopes). A bar where one trade exits and the next enters (stop-and-reverse,
same-bar re-entry) is split: each trade is charged the bar's return less the other trade's reference leg there (summed
or compounded, whichever the engine did); if only that shared bar disagrees the drift is classed AT_SHARED_BAR, so
read the neighbour too. A trade whose fixed position is worth <= 0 at some bar is RUIN even when the engine marks it
correctly: short 100 -> 250 -> 100 books 0, equity is gone, and prod(1+static) would say 1.0.

## The tool (ships with this skill): `equity_trade_telescope.py`, pure stdlib, selftest 19/19

```
python equity_trade_telescope.py --json run.json              # per-trade table, notes, verdict
python equity_trade_telescope.py --engine "python adapter.py" # 4 paths x side +1/-1, no stop/target
python equity_trade_telescope.py --selftest
from equity_trade_telescope import check, report, exit_code, run_probes, reversal_run   # reversal_run: shared bar
```

Exit 0 RECONCILED, 1 any drift, 3 a status only (NEEDS_EQUITY_START, POS_SPANS_UNMATCHED: something could not be
checked; that is not a pass).

`run.json` = {close, open/high/low (optional), pos, ret or (equity + equity_start), pos_ret (optional), trades:
[{entry_idx, exit_idx, entry_px, exit_px, side, size, cost, reason: signal|stop|target|open}]}. An adapter reads a
probe {open, high, low, close, side, size, entry_signal, exit_signal, stop, target, max_hold, cost} on stdin and
prints run.json, so the engine itself can be numpy/numba. Every probe has stop = target = max_hold = 0, so
`--engine` never exercises stops or targets: check those with a `--json` run of the engine on real or walk data. The probes are 100 -> 80 -> 100, 100,100,50,100, a
monotone rise (open = previous close) and a gapped path whose fills sit on gap legs, each for side +1 and -1. `equity_start` is the equity before bar 0, in the engine's units (10000
for a dollar curve): leave it out and equity[0] is taken as the start when no trade covers bar 0 (a note says bar 0
is then unchecked), else the verdict is NEEDS_EQUITY_START rather than a guess.

The selftest replays the incident with stdlib replicas of the pre-fix marker and the fixed one: pre-fix on
100,100,50,100 short DIVERGES at bar 3, equity 0.0 vs 1.0, SHORT_REBALANCED_PER_BAR; 100,80,100 gives 0.9 vs 1.0;
the fixed marker reconciles both; both markers reconcile every long probe (why a long-only check was blind); a seeded
random walk (seed 7) with a 2% stop and pos zeroed on the stop bar gives EXIT_BAR_DROPPED on 68/68 stopped trades,
and dot(pos,R) 1.6472 against the trades' own legs 0.4047 (both linear sums): the gap +1.2426 is exactly the -1.2426 of
dropped stop legs; holding through the stop bar with the fill at the stop reconciles, dot = legs = 0.4047. A look-ahead pos (the
same walk, no stop, pos = 1 also on the signal bar before 62 entries, bars no trade holds) is POS_OUTSIDE_TRADE, exit
1, dot_all 0.7339 against the in-window 0.4310; before this check it came back RECONCILED, exit 0. (Compare
dot with `legs`, never with static_sum: the held 2%-stop run's dot 0.4047 is above its static_sum 0.3983 too.) A correct
stop-and-reverse engine reconciles with the shared bar added or compounded; a reversal short -> long on the pre-fix
marker flags the short SHORT_REBALANCED_PER_BAR and the long AT_SHARED_BAR; short 100 -> 250 -> 100 is RUIN at bar 2;
a dollar equity curve reconciles via equity[0] or equity_start=10000 and is NEEDS_EQUITY_START with a bar-0 trade.
Gapped data (opens off the close, as on real bars): the fixed marker with the kernel's close-anchored mask gives
POS_SPANS_UNMATCHED on the gapped probe and on 28/28 trades of a gapped walk (seed 3), exit 3, no drift, and
RECONCILED with pos left out or with pos/pos_ret on the trade's spans; with a 2% stop the 17/17 stopped trades are still
EXIT_BAR_DROPPED and the 11 signal exits carry no drift; with 'reason' stripped, the 3 stops that gapped through and filled at the
open read as signal exits and get POS_SPANS_UNMATCHED plus a note instead of EXIT_BAR_DROPPED; a hole in the mask or a mask held through the exit close stays
POSITION_PNL_DRIFT. Checked against the real kernels too: the probes flag all four short paths of `wild/kernels.py`
at 979fd041^ (SHORT_REBALANCED_PER_BAR) and reconcile the six ungapped ones at 979fd041; the gapped pair there is
POS_SPANS_UNMATCHED (exit 3) because the kernel's pos is a close-anchored mask. The incident's golden:BTC:1h short
sma(50) Rule (24 trades) at 979fd041: engine equity 0.985199 = fixed reference, POS_SPANS_UNMATCHED on 19 trades;
RECONCILED with pos left out.

## What it does NOT do

- It does not judge whether the trades are right: fills, gaps and stop levels are `stop-fill-through-gap`'s job, and
  an engine that books a wrong trade and marks it consistently reconciles. It checks the engine against itself.
- A Weights strategy that rebalances to a target weight every bar by design is not a fixed position; do not run it
  through (a). Per-bar rebalancing is a bug only where the engine reports static trades.
- Cost is assumed charged additively on the entry and exit bars (as `wild` does); another convention shows up as small
  COMPOUNDING_DRIFT of order cost x return. Pass `--tol` only after you know which convention it is - widening the
  tolerance to make a drift go away is weakening a check.
- (b) models one thing: a close-anchored held mask scored over the trade's own spans (entry -> c[e] -> ... -> exit).
  `pos_ret` can fix R on those spans (the entry bar from the fill), but nothing can fix a pos that is 0 on a bar the
  trade held (a signal exit filled at open[x] holds c[x-1] -> open[x]); that is POS_SPANS_UNMATCHED. A pos decided at
  close t-1 and scored against open-to-open returns (wild's post-fix timing null, `fire.timing_inputs`) cannot be
  expressed at all and comes out POSITION_PNL_DRIFT on every trade: do not run that null through (b); check it with
  its own certificate's Rule worlds.
- Without a `reason` field an exit is classed by its fill: at open[x] it reads as a signal exit. A stop or target
  that gapped through and filled at the open is then indistinguishable from one and loses its stop-bar check: it
  gets the status POS_SPANS_UNMATCHED (with a note; a status, never a pass) instead of EXIT_BAR_DROPPED. Emit
  `reason` from the adapter (the session's ett_wild_adapter.py did not).
- Pass `pos` only when it is the series your null really scores. An engine's own held mask usually is not, and a
  failing (b) fails the whole run: leave `pos` out (in run.json or the adapter's output) to get an (a)-only verdict.
- Ruin inherited from an earlier trade (equity already 0) shows as drift on later trades; read the first RUIN.
- The probes never reverse: a stop-and-reverse or same-bar re-entry engine is checked through its own `--json` run
  (the selftest's `reversal_run` shows the shape). Trades overlapping on more than one bar (a portfolio, pyramiding)
  are outside its model: each bar is split only by the other trades' reference legs on it.
- On a shared bar a drifting neighbour spills into the other trade (AT_SHARED_BAR); the trade flagged by kind
  (REBALANCED/UNEXPLAINED) is the one to read first.
