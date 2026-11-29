---
name: isotonic-calibration
description: Recalibrate forecast scores or probabilities into honest outcome rates with isotonic regression (pool-adjacent-violators), a monotone non-decreasing map you can apply to new scores, and report training Brier before vs after plus a reliability table. Use this whenever Max has a model, signal, or crowd/market price whose ranking is good but whose probabilities are off (overconfident, underconfident, squashed), wants to "fix the calibration", turn raw scores into probabilities, map a score to a hit rate, fit a monotone curve, apply PAVA or isotonic regression, or asks "when it says 70%, how often is it actually right?". Pairs with calibration-check, kelly-sizing and capillary.
---

# isotonic-calibration

A forecaster can rank outcomes well and still be scaled badly, for example a "70%" call that comes true 55% of the time. Isotonic regression learns the best least-squares map from score to realized rate under one assumption only: higher score never means lower rate. PAVA does this exactly. It sorts by score, pools ties, and merges adjacent blocks whose rates go the wrong way. The resulting step map turns any monotone score into a calibrated probability without assuming a curve shape (unlike Platt/logistic scaling).

## The tool (ships with this skill)

`isotonic.py` - pure stdlib, selftest 11/11:

```
from isotonic import fit_isotonic, calibrate, pava, reliability
model = fit_isotonic(scores, outcomes, weights=None)  # -> knots, values, brier_before/after, reliability_before/after
calibrate(model, new_scores)                           # interpolates between knots, clamps at the ends
python isotonic.py --selftest   # overconfident forecaster: training Brier 0.2465 -> 0.2258
```

- Guarantees: the output is monotone non-decreasing. Weighted PAVA matches the exact max-min formula on random arrays. When the scores are probabilities in [0,1], training Brier can never go up, because the identity map is itself a feasible monotone fit.
- Weights are optional and must be positive. A weight of 2 is the same as duplicating the sample. It rejects length mismatches, NaN/inf and non-positive weights.

## Uses and limits

Use it to recalibrate a model's probabilities before feeding them to `kelly-sizing`, to turn a signal score into an expected hit rate, or to de-bias crowd or market prices once `calibration-check` has shown they are miscalibrated. `calibration-check` diagnoses miscalibration. This tool repairs it. The main caveat is that the fit is **in-sample**: the training Brier and the near-zero in-sample ECE are optimistic by construction. Fit on one period and score on a later one, and expect a jagged, overfit step map when there are few samples per block. Anything trading-related is paper-only research.
