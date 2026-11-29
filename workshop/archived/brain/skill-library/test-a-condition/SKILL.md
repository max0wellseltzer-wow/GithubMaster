---
name: test-a-condition
description: The honest procedure for testing any trading condition or indicator idea of Max's across stocks (or a single market) with experiments/stock_scan.py. Use whenever Max asks "what happens when X", "does Y work", "scan for Z", "test this condition", or proposes a new indicator combination. Produces a result that already survived the four ways every edge here has died.
---

# test-a-condition

Max's question, rephrased as a condition: `<indicator id>:<plot title> <rule> [threshold]`, joined with AND. Example:
`adaptivemodernrsi:Active RSI cross_below 30` AND `volumedivergence:Volume Spike nonzero`.

## 1. Pre-mortem (two lines, before any run)
Name which of the four deaths this idea is most likely to die of (see `GRAVEYARD.md`) and the cheapest check:
EXPOSURE (it only earns by being invested less/more), SELECTION (best of many tries), ARTIFACT (bad data), COST
(fees and illiquid stocks). Writing it first is design rule 6; it takes a minute.

## 2. Is the indicator ported?
`experiments/fast_indicators.py` has Active RSI and Volume Spike, verified bar-for-bar against PyneCore. Any other
indicator is slow (about 6 minutes per stock through `condition_pnl.py`) until ported and verified with
`experiments/fast_indicators_verify.py`. Do not use an unverified port.

## 3. Run it with the filters that remove the cheap deaths
```
python tools/receipt.py <name> -- python -I experiments/stock_scan.py --no-etf --min-price 5 --min-dollar-volume 1e6 --when "<cond>" --when "<cond>"
```
The receipt gives the numbers an id you can cite. `--today 3` is a screen of recent firings, not a result.

## 4. Read the answer in this order
a. Trades and stocks (small counts decide nothing). b. Mean per trade **against buying any filtered day** (the
baseline). c. The luck test p, and the **charged p** (the best of all backtests run so far). d. Is the filtered
result alive or only the unfiltered one (penny-stock illusion)? e. The edge-over-time line.

## 5. Say it plainly
"No edge" is a finished answer; write it in `GRAVEYARD.md` with the numbers. A p below 0.05 after charging for the
search is a LEAD, never a result: it needs a short written plan committed before one look at data it has not seen.
Nothing is tradable until Max says so in writing.

## The tool (ships with this skill)
```
python ~/.claude/skills/test-a-condition/condition_test.py data.json --tries 12 --cost 0.016 --perms 2000
#   data.json = {"returns": [forward return per day], "condition": [true/false per day]}
python ~/.claude/skills/test-a-condition/condition_test.py --selftest
# library: from condition_test import test_condition
```
The generic core of step 4 for any return series: trades, conditional mean vs the buy-any-day baseline, a seeded
permutation p, the CHARGED p for the number of conditions tried (Sidak), the mean after a round-trip cost, and the edge
in each half of time; verdict TOO FEW / NO EDGE / LEAD (never "tradable"). In the repo, `experiments/stock_scan.py`
under `tools/receipt.py` remains the in-repo option (it supplies the filters and the receipt id).
