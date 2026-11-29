---
name: evt-tail
description: Measure how fat a loss tail really is and estimate extreme VaR / expected shortfall with extreme value theory - the Hill tail-index estimator and peaks-over-threshold (generalised Pareto fit by probability-weighted moments) giving VaR and ES at 99%, 99.9% and beyond - compared against the normal-distribution answer. Use this whenever Max asks "how bad can a day get?", "what's our 1-in-1000 loss?", sizes positions or stops against tail risk, sees crypto/small-cap/option returns with crashes, or relies on a normal-based VaR or a historical quantile with almost no data past 99% (paper-only research). Pairs with drawdown-stats, monte-carlo-paths, garch-vol, kelly-sizing, vol-targeting and copula-dependence.
---

# evt-tail

Normal-distribution risk models fail exactly where it matters: on Student-t(4) data, a normal 99.9% VaR said 4.35 when the truth was 7.17. Historical quantiles fail differently, because there are only a handful of observations past 99.9%. Extreme value theory fits just the tail with a generalised Pareto distribution and extrapolates from that shape.

## The tool (ships with this skill)

`evt_tail.py` - pure stdlib, selftest 7/7:

```
from evt_tail import hill, pot, normal_var
hill(losses, k=100)                    # tail index xi from the k largest losses
fit = pot(losses, threshold_q=0.95)    # -> {u, xi, sigma, n_exceed, var(q), es(q)}
fit["var"](0.999), fit["es"](0.999)
python evt_tail.py --selftest
# Pareto(3): Hill xi 0.347 (true 0.333); t(4) 99.9% VaR: EVT 6.90, normal 4.35, true 7.17
```

- Pass losses as positive numbers (`-returns`).
- Reading xi: 0 is a thin tail; above 0.5 the variance is infinite; at 1 or above the mean is infinite and `es` returns inf.
- `threshold_q` trades bias for variance. Re-run at 0.90, 0.95 and 0.975; if the answers move a lot, the tail estimate is fragile.

## Uses and limits

Use it for tail-risk sizing and stress numbers. Treat the result as an estimate with wide error bars: on 20,000 Student-t(4) draws the fitted xi was 0.19 against a true 0.25 (a known second-order bias at a 95% threshold), though the 99.9% VaR was still within 4%. It assumes independent, identically distributed losses. Volatility clusters, so for conditional risk filter first (`garch-vol`) and fit the tail of the standardised residuals. It needs thousands of observations to say anything about the 99.9% level. Paper-only.
