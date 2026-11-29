---
name: correlated-null
description: Build the null world that keeps what an independent random-walk null loses - shuffle whole CROSS-SECTIONS of real returns in time together, so every market keeps its own fat-tailed distribution and the markets keep their correlation, while any order in time (trend, reversion, any edge) is destroyed - and measure a gate's false-survivor rate on it with a Wilson upper bound. Use whenever a test judges many markets, assets or signals at once, or when a gate looks clean on independent nulls (on 2026-11-07 a gate passed 0 of 220 on independent walks and 35 of 440 on correlated shuffles, which exposed a leak in the gate; fixed, it passed 0 of 440; corrected 2026-11-07, after the gate fix: that 0 of 440 came from a gate that passed nothing, not even a planted edge, and on the fixed gate the same nulls pass 2 and 3 of 220). Pairs with null-calibration-certificate, effective-trials, signal-nulls and pbo-overfit.
---

# correlated-null

**Why independent nulls flatter a gate.** Independent random markets average their noise away when pooled, so a pooled
statistic looks calmer under the null than it can on real, correlated markets. A gate calibrated that way lets through
far more luck in reality than its calibration claims.

**The fix.** Permute the TIME index of the whole aligned return matrix at once: row t of every market moves together.
This keeps:
- each market's return distribution, fat tails included;
- the cross-market correlation, because the same weeks stay together.

It destroys every relation between a return and the returns before it, which is exactly what a trading edge needs.

## The tool (ships with this skill): `correlated_null.py`, pure stdlib, selftest 3/3

```
from correlated_null import shuffle_cross_sections, false_survivor_rate
nulls = shuffle_cross_sections(matrix, seed)     # matrix: rows = time, columns = markets (None for missing)
false_survivor_rate(passes, trials)              # -> (rate, wilson_low, wilson_high)
python correlated_null.py --selftest
```

## Uses and limits

- Run the WHOLE pipeline, unchanged, on 20 or more shuffled universes. Expected false survivors = rate x number of
  real candidates. Real survivors above the Wilson upper bound are evidence; at or below it they are luck.
- Markets listed later get missing cells after shuffling. Filling them from the same market's own returns at random
  breaks their correlation (the PR #110 review, finding 9). wild/universe.py now fills them through a one-factor model
  of the cross-section, which keeps the shared factor; correlation beyond that factor is still not kept for a filled
  cell. Report that.
- The null destroys autocorrelation, so a strategy that only harvests linear autocorrelation (trend) will fail it.
  That is the point: it asks whether timing beats a world with no timing.
- Measured 2026-11-07 on 38 Kraken weekly markets, 11 templates, 20 + 20 shuffled universes:
  - before the PR #110 review's fixes, 35 of 440 verdicts passed (25 of 220 at seeds 101-120 in
    `wild/runs/2026-11-07/observatory_weekly_38_final.txt`, 10 of 220 at seeds 700-719), 8%, with 1 real survivor;
  - after them (the out-of-sample window no longer overlaps selection; the DSR no longer counts correlation twice),
    0 of 440 (Wilson 95% upper 0.9%), and 0 real survivors (`wild/runs/2026-11-07/address_four_limits_v2.log`).
  - *Corrected 2026-11-07, after the gate fix (code ceee00de): that 0 of 440 came from a gate that passed nothing,
    not even a planted edge, so it was no calibration at all. On the fixed gate the same nulls pass 2 of 220 (Wilson
    95% upper 3.3%; seeds 101-120 per a comment at `wild/runs/2026-11-07/address_four_limits_v3.py` line 60) and 3 of
    220 (seeds 700-719), and the real 38 markets give 3 survivors of 11 templates and 560 rows tried, all trend
    (vol_target_trend, macd_cross, trend_weight; the log's YIELD line: luck alone expects 0.10, up to 0.36). No null
    universe reached 3; by arithmetic from the per-universe counts, not a logged verdict, that is a permutation p of
    (0+1)/(20+1), about 0.048 (`wild/runs/2026-11-07/address_four_limits_v3.log`,
    `observatory_weekly_38_v5_gate_fixed.txt`). On the
    330 Binance weekly markets it gives 0 survivors (0 in 10 nulls). A null that passes 0 is as suspect as one that
    passes 8%: plant a known edge and check the gate finds it before reading either number.*
  The lesson stands and gets sharper: a null that passes 8% is reporting a leak in the gate, not luck. Find it before
  reading any real survivor.
