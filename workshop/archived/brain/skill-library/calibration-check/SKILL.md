---
name: calibration-check
description: Decide whether a set of probabilistic forecasts (prediction-market prices, model probabilities, crowd odds) is trustworthy or mispriced, with falsifiable numbers - reliability curve, calibration slope, favorite-longshot slope, and Brier skill vs climatology, each costed and liquidity-gated before anything is called tradable. Use whenever Max says calibration, favorite-longshot, "are the odds efficient", "is there a bias", Brier, or when you have forecasts and realized outcomes and want to know if the forecaster is any good. Part of the honest-research series.
---

# calibration-check

A probability is a claim that can be graded. Grade it before you trade against it. Every step is a number that can come out "no bias here" - and usually does.

## The recipe

1. **Reliability curve.** Bin forecasts by predicted p, plot realized frequency against p. On the diagonal = calibrated. Off it, systematically, = a bias worth naming.
2. **Calibration slope.** OLS of realized outcome y on predicted p. Slope ~1 and intercept ~0 = calibrated. Slope < 1 = overconfident; > 1 = underconfident.
3. **Favorite-longshot slope.** OLS of (y - p) on (p - 0.5). Positive = the classic favorite-longshot bias (longshots overbet, favorites underbet). Report a ROBUST t on the slope.
4. **Brier + SKILL vs climatology.** Brier alone is meaningless - report skill = 1 - Brier/Brier_climatology, where climatology is the base-rate forecaster. Positive skill = the forecasts beat guessing the base rate; <=0 = they do not.
5. **Tradability gate.** A bias is only tradable AFTER a realistic cost (half-spread, round-trip) and a liquidity filter. Compute the slopes on liquid names only and charge the spread, or you are "trading" noise in untradeable markets.

## Reading it honestly

- A favorite-longshot slope with |t| < 1 means NO detectable bias. Do not trade a non-signal. Say "calibrated, no bias" plainly.
- Use robust / clustered standard errors (outcomes within an event are not independent).
- A calibrated crowd is the usual finding. The edge, if any, is then STRUCTURAL (cross-venue divergence, resolution-source risk), not a simple mispricing - hand off to the **candidate-then-gate** skill.

## Code in this workspace

`experiments/prediction_market_calibration.py` - `reliability`, `favorite_longshot`, `brier`, `_ols_robust`, `tradable`, plus `harvest_markets`/`harvest_prices` (see the harvest-ceilings skill for the API traps).

## Proof it works (this workspace, 2026-10-13)

Liquid AND thin-tail Polymarket came back near-perfectly calibrated: favorite-longshot |t| < 1 everywhere, calibration slope ~1.0, crowd Brier skill +0.52. Verdict reported honestly: naive bias-trading is DEAD; the open edges are structural and gated by the hard entity-resolution problem. The study's value was the clean negative.

## The tool (ships with this skill)

```
from calibration import grade
grade(probs, outcomes)    # -> {calib_slope, fls_slope, brier, brier_skill, reliability, n}
python calibration.py --selftest    # 6/6
```
`calibration.py` is the portable grader: reliability table, calibration slope, favorite-longshot slope, Brier and Brier skill vs the base rate - no harvesting, just forecasts and outcomes. The repo's `experiments/prediction_market_calibration.py` remains the data-harvesting version.
