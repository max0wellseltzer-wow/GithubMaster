---
name: sprt-sequential
description: Decide "is this edge real?" as forward results arrive one by one, with no peeking penalty - Wald's Sequential Probability Ratio Test for win rates (Bernoulli) and mean returns (Gaussian, known sigma), fixed accept/reject boundaries from alpha and beta, a truncation that reports "inconclusive" (never a pass), and the fixed-sample size for comparison. Use this whenever Max checks a forward/paper record repeatedly, asks "can we stop yet?", "has this strategy proven itself?", "how many more trades do we need?", sets a promotion or kill rule for a live-paper signal, or is tempted to stop the moment a p-value dips under 0.05 (paper-only research). Pairs with forward-score, pre-register, calibration-check, deflated-sharpe and candidate-then-gate.
---

# sprt-sequential

Checking a forward record after every trade and stopping as soon as the p-value dips under 0.05 is a classic way to fool yourself. In the selftest, peeking after every trade "found an edge" in 34% of coin flips. SPRT is designed to be checked after every observation: it keeps a running likelihood ratio, and the stop boundaries keep error rates near the chosen alpha and beta. It also tends to finish sooner than a fixed-size test.

## The tool (ships with this skill)

`sprt.py` - pure stdlib, selftest 7/7:

```
from sprt import BernoulliSPRT, GaussianSPRT, fixed_n_bernoulli
t = BernoulliSPRT(p0=0.50, p1=0.55, alpha=0.05, beta=0.20, max_n=5000)
for win in outcomes:
    if t.update(win) != "continue":
        break
t.decision   # accept_h1 (edge) | accept_h0 (no edge) | inconclusive (hit max_n) | continue
python sprt.py --selftest
# 50% vs 55% win rate: false-edge 4.8%, power 80.3%, mean 340 trades vs 617 for a fixed test; naive peeking 34%
```

- Pre-register `p0` (no edge), `p1` (the smallest edge worth having), `alpha`, `beta` and `max_n` before the first trade (`pre-register`). Choosing them after seeing data defeats the test.
- `GaussianSPRT(mu0, mu1, sigma)` works on per-trade returns. Take sigma from history, not from the forward data.

## Uses and limits

Use it as the promotion or kill rule in `forward-score`. Error guarantees assume independent observations from a fixed distribution. Overlapping positions or a regime change break that. The test is only as good as its hypotheses: an edge of 0.52 when you tested 0.50 vs 0.55 can wander for a long time and end "inconclusive", which is the honest outcome. Paper-only.
