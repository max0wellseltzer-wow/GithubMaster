---
name: pass-anatomy
description: Give every real PASS (a trade list whose mean is significantly positive) the same ablations as matched null passes - drop the best trades, the weaker time half, a 10% trimmed mean - and measure what share of no-edge passes, resampled from the pass's own demeaned trades, are at least as deep on every axis; NULL-LIKE when luck routinely builds passes like this one, DISTINCT when it does not. Use this whenever a backtest, screen or gate reports a PASS that will be promoted, when Max asks "is this pass real or luck?", "what is this pass made of?", "would a random strategy pass the same way?", and after a validation campaign names its false passes. Paper-only research. Pairs with self-attacking-referee, signal-nulls, drawdown-stats, bootstrap-ci and forward-score.
---
# pass-anatomy

## The problem (deep mine B 4.8 and experiments/false_pass_namer.py, read 2026-10-16)
`experiments/name_false_passes.py` named the 17 null passes of the 10-06 validation campaign (14 LUCK, 3
OUTLIER) but the same ablations were never run on the REAL passes. Doing it with labels alone would not work:
in the namer's recorded campaign (2026-10-07) 129 of 141 passes of a planted real edge were labelled LUCK, and so
were 17 of 18 clean-null passes. "Nothing undid it" describes both. What differs is depth: a real edge stays deep
when the best trades are dropped, in both halves and trimmed; a lucky pass sits at the threshold on every axis.

## Procedure
1. Export each pass's per-trade returns in time order (CSV: pass, ret).
2. Run the tool. For each pass it builds up to `--nulls` null passes from the pass's own demeaned trades (same
   n and shape, zero edge), ablates them identically, and counts how many dominate the real pass on all four axes.
3. Report the share beside the PASS. NULL-LIKE (share >= 0.05) -> do not promote on this evidence; the p-columns
   say which axis is thin (drop = outlier-carried, half = one lucky stretch, trim = fat tails). DISTINCT -> on to
   forward testing; this is evidence about shape, not a second significance test.

## The tool
```
python pass_anatomy.py passes.csv --pass-col strategy --ret-col ret --nulls 200
pass                 p base   p drop   p half   p trim  nulls  share  verdict
strong               0.0000   0.0000   0.00..   0.0000    150  0.000  DISTINCT
two_big_trades       0.0488   0.1861   0.2003   0.0535    150  0.407  NULL-LIKE
python pass_anatomy.py --selftest
```
(rows are the selftest's planted cases). Exit 3 when any pass is NULL-LIKE.

## Proof (selftest 8/8)
One-sided t matches the t table (t 2.875, df 9 -> 0.0092). A 0.6-sd edge over 60 trades: share 0.000 DISTINCT.
A weak drift carried over the line by two +5 trades: base p 0.049, drop-best p 0.186, share 0.407 NULL-LIKE.
A no-edge series that passed at p 0.042: NULL-LIKE. Non-passes are not judged; domination needs every axis.
Planted 4, caught 4 (domination any-axis, nulls not demeaned, drop removes the worst trades, share rule loosened).

## Limits
Resampling treats trades as exchangeable: overlapping or clustered trades need a block null first
(self-attacking-referee). Small passes (n < 20) give coarse halves. Pairs with self-attacking-referee,
signal-nulls, bootstrap-ci, drawdown-stats and forward-score.

## Provenance
- skill-foundry dry run 2026-10-16: `pass-anatomy: PASSES ALL GATES` (finder top hit forgery-plan norm 0.22 vs 0.6; metaphor BUILD; no collision).
- Concrete use: run the real CONFIRM passes recorded by tv-tests' validation replay through it, the step name_false_passes.py did only for null passes.
