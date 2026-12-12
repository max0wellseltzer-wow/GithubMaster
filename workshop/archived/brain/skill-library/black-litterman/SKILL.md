---
name: black-litterman
description: Combine market-implied expected returns (reverse-optimised from market weights and a covariance) with Max's own views - absolute ("A returns 5%") or relative ("A beats B by 2%") - each weighted by confidence, via the Black-Litterman posterior, then turn the blend into mean-variance weights that move away from the market only as far as the views justify. Use this whenever Max has opinions or signals about some assets and wants portfolio weights, gets extreme or unstable weights from a mean-variance optimiser, asks "how do I add my view to the portfolio?", or wants to tilt a benchmark by a signal with a controlled confidence (paper-only research). Also does Meucci entropy pooling - reweight a scenario set to the probabilities closest to the prior (minimum relative entropy) that satisfy mean, ranking or tail-probability views, for non-normal scenarios or views on more than means. Pairs with cov-shrinkage, risk-parity, kelly-sizing, ic-decay and vol-targeting.
---

# black-litterman

Feed an optimiser your own return guesses and it bets everything on the small differences between them. Black-Litterman starts from the returns that would make the current market portfolio optimal. It then moves only the assets your views cover, and only as far as your confidence allows. With no views you hold the market. With a certain view the posterior satisfies it exactly. Everything in between blends the two.

## The tool (ships with this skill)

`black_litterman.py` - pure stdlib, selftest 9/9:

```
from black_litterman import implied_returns, posterior, weights
pi = implied_returns(Sigma, w_mkt, delta=2.5)
mu = posterior(Sigma, pi, P=[[1, -1, 0, 0]], Q=[0.03], tau=0.05, confidence=[1.0])
w  = weights(Sigma, mu, delta=2.5)
python black_litterman.py --selftest
# view "A beats B by 3%": A-B spread -1.4% (prior) -> +0.8% (posterior); A 35% -> 62%, B 25% -> -2%
```

- Each row of `P` is one view. Use +1 on a single asset for an absolute view, or +1/-1 for a relative one; `Q` holds the view returns.
- `confidence` scales the default view uncertainty, Omega = diag(P τΣ P'): 1 is neutral, larger trusts the view more. You can pass `Omega` explicitly instead.
- `delta` is risk aversion; `tau` scales how uncertain the prior is.

## Uses and limits

Use `cov-shrinkage` for Sigma, not a raw sample covariance. The weights are unconstrained and can go short, as in the selftest. Add your own caps, or route them through `risk-parity`-style budgets. The output is only as good as the views: one strong but wrong view moves the portfolio hard. Measure a signal's real skill first (`ic-decay`) and set its confidence from that, not from conviction. The default tau and delta are conventions, not estimates. Paper-only.

## Entropy pooling (merged from entropy-pooling, added 2026-10-16)

Black-Litterman moves a mean vector under a normal model. Entropy pooling works the other way round: keep S scenarios (historical or simulated return rows) fixed and change their probabilities. The posterior q is the distribution closest to the prior p, measured by relative entropy KL(q||p), that satisfies the views. Source: Meucci (2008) "Fully Flexible Views" (from memory - verify).

```
from black_litterman import entropy_pool
r = entropy_pool(scenarios, prior_probs=None, views=[
        (lambda x: x[0], "==", 0.02, "E[r_A] = 2%"),
        (lambda x: x[0] - x[1], ">=", 0.0, "A beats B"),
        (lambda x: 1.0 if x[0] < -0.05 else 0.0, "==", 0.1, "P(r_A < -5%) = 10%")])
r["q"], r["mean"], r["cov"], r["kl"], r["ens"], r["views"]   # views: name, op, target, achieved
```

- A view is `(fn, op, target[, name])`, where `fn(row)` is any scenario function and op is `==`, `<=` or `>=`. You can also pass raw rows `A q = b` and `G q <= h`. The prior is uniform by default.
- The solver works on the convex dual, with q_s proportional to p_s exp(-sum_k theta_k a_ks). It runs damped Newton (Armijo backtracking) and keeps the inequality multipliers at or above 0. It is pure stdlib, with `matrix_lite.solve` for the Newton step.
- `ens` = exp(-sum q ln q) is the effective number of scenarios. When it falls far below S, the views are being met by a handful of scenarios, so treat the result as fragile.
- Infeasible views raise ValueError. A single view whose target lies outside the scenario range is caught up front. Views that conflict jointly are caught when the dual diverges or fails to converge (residual above 1e-8). A target exactly at a scenario extreme is feasible but puts all the weight on a few scenarios.
- With no views, q is the prior exactly and KL = 0. Selftest: a mean view on 250 seeded scenarios is hit to 1e-8 in 5 Newton iterations, and a planted view above the maximum scenario return is rejected.
- Use it when the scenarios are fat-tailed or skewed, or when a view concerns a probability or a ranking rather than a mean. Feed the posterior mean and cov to `weights` or to a scenario-based optimiser. Paper-only.
