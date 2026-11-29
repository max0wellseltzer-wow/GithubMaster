---
name: signal-nulls
description: Give a trading signal an honest significance verdict - Newey-West/HAC t-statistics for autocorrelated returns, a family/multiplicity bar (|t|>2.5, Bonferroni for best-of-N), a realistic cost charge before any edge is claimed, and the sharp lesson that a naive in-time shuffle null is MIS-SPECIFIED for autocorrelated series (the shuffled |t| explodes above the real one), so you shuffle a gross-return leg and compare native HAC t instead. Use whenever you compute a t-stat, p-value, Sharpe, or a shuffle/random baseline for returns, and whenever a statistic looks suspiciously huge - and to compute a statistic together with its matched shuffle-null in one call (pair production - anti-p-hacking by construction) whenever an ordering/autocorrelation/timing effect is measured or a number that could be noise is about to be reported. Part of the honest-research series; the statistical toolkit under test-a-condition and doubt-mind.
---

# signal-nulls

A t-stat on returns is almost always too big for an honest reason you have not corrected for yet. These are the corrections, and the one shuffle trap that inverts the whole test.

## The toolkit

- **HAC / Newey-West t-statistics** for anything built on overlapping windows or autocorrelated returns. Plain OLS/iid t-stats overstate significance badly when returns are serially correlated - which they always are. Report the NW t, say the lag.
- **A family / multiplicity bar, set up front.** |NW t| > 2.50 for a family; Bonferroni-adjust for the best-of-N cell (~2.8 for the best of 5). Declare it before scoring (see pre-register) and report the WHOLE ladder, not the winning cell alone.
- **Charge realistic costs before claiming an edge.** Per-name half-spread, round-trip, at the real turnover. Gross-positive / net-negative is the single most common death of a "signal" here.
- **Report selection cost.** The best of many backtests is biased upward; state how many you ran. A p below 0.05 after charging for the search is a LEAD, not a result.

## The shuffle trap (this is the sharp one)

A naive **in-time shuffle** of an autocorrelated return or signal series is **mis-specified**: shuffling destroys the autocorrelation that inflated the real t-stat, so the **shuffled |t| explodes far above the real |t|** - making a genuine signal look like noise, or inverting the direction of the test.

**Tell** it is happening: your shuffle control's |t| is much LARGER than the real |t|, not smaller.

**Fix**: do not shuffle the final autocorrelated statistic. Shuffle a **gross-return leg** (permute the specific quantity whose null you actually want to test) and compare the **native HAC t** of real vs shuffled. State exactly which quantity you permuted and why.

## The tool (ships with this skill)

`signal_nulls.py` (in this skill's folder) is the implementation, pure stdlib, with a selftest that reproduces the trap:

```
from signal_nulls import nw_tstat, naive_time_shuffle_tstats, gross_leg_shuffle_means, share_ge
t = nw_tstat(strategy_daily_returns)                               # Newey-West HAC t for H0: mean == 0
null = gross_leg_shuffle_means(gross, strategy_fn, draws=500)      # the CORRECT null; p = share_ge(null, real)
python signal_nulls.py --selftest                                 # 6/6 (HAC sign, the trap, the right null)
```

`nw_tstat` is the HAC-t "judge" the self-attacking-referee skill (and its null tournament) consumes from here. `naive_time_shuffle_tstats` exists only to DEMONSTRATE the trap (its |t| inflates); use `gross_leg_shuffle_means` for a real null.

## Statistic + null in one call (merged from pair-production)

A photon makes an electron AND a positron - never one alone. `pair_production.py` returns the real statistic (particle) and its matched time-shuffle null (antiparticle) in a single call, so the number can never be reported without the null.

```
from pair_production import produce_pair, lag1_autocov
pr = produce_pair(series, stat=lag1_autocov, draws=500, seed=0)
# pr = {particle, antiparticle_median, p_right, verdict}
python pair_production.py --selftest   # 6/6; a real effect gets a small p, pure noise ~0.5
```
The statistic MUST be shuffle-sensitive (ordering/autocorrelation, like `lag1_autocov`); a plain mean is permutation-invariant, so its shuffle null is vacuous. A small `p_right` is a lead for `pre-register` + `forward-score`, not a result.

## Proof (this workspace, 2026-10-13)

On the per-stock reversion test, a naive signal time-shuffle produced shuffled |t| 7.43 >> real |t| 1.81 - the control was mis-specified for autocorrelated returns. It was reported honestly and re-run with a gross-shuffle leg and native HAC t, which gave a sane null. See `experiments/per_stock_reversion.py` and `experiments/vr_reversal.py`.
