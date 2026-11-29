---
name: garch-vol
description: Fit a GARCH(1,1) volatility model to a return series by maximum likelihood and report persistence, long-run variance, the half-life of a vol shock, and an h-step variance forecast that mean-reverts to the long-run level. Use this whenever Max wants to model or forecast volatility, asks whether vol clusters or how long a vol spike lasts, wants a conditional/time-varying variance instead of a flat stdev, needs a vol forecast for position sizing or vol targeting, mentions GARCH, ARCH, volatility clustering, vol persistence, vol regimes or "how fast does volatility calm down?". Pairs with welford-stats, hmm-regimes and kelly-sizing.
---

# garch-vol

Volatility clusters: a big move today makes another big move tomorrow more likely, and the effect fades geometrically. GARCH(1,1) captures that with one line, sigma2_t = omega + alpha*r_{t-1}^2 + beta*sigma2_{t-1}. alpha says how hard a shock hits, alpha+beta says how long it lingers, and the variance forecast drifts back to a long-run level. That makes it a better vol estimate than a flat stdev or a fixed-window EWMA whenever volatility has bursts.

## The tool (ships with this skill)

`garch.py` - pure stdlib, selftest 11/11:

```
from garch import fit_garch, forecast_variance, garch_variances, simulate_garch
fit = fit_garch(returns)          # -> omega, alpha, beta, persistence, long_run_var, half_life, loglik, next_var
forecast_variance(fit, h=10)      # -> [E var t+1 .. t+10], mean-reverting to long_run_var
python garch.py --selftest        # simulated truth alpha+beta=0.95 -> fitted 0.9482; half-life 13.51 periods
```

- The fit is a Nelder-Mead search over a reparametrization that enforces omega>0, alpha>=0, beta>=0, alpha+beta<1 by construction. `garch_variances` raises if you pass parameters with alpha+beta>=1.
- The selftest checks that the MLE log-likelihood is at least the likelihood at the true parameters, that the forecasts converge monotonically to omega/(1-alpha-beta), and that pure i.i.d. noise gives an alpha near 0.
- Returns are used as given (mean zero assumed). Pass `demean=True` to subtract the sample mean. It needs at least 20 returns, and in practice you want 1000 or more.

## Uses and limits

Use it for a vol forecast for vol targeting or Kelly sizing, for measuring how quickly a market calms after a shock (half-life), or as a time-varying variance for z-scoring returns. The main caveat is that the fit is **in-sample**: parameters chosen on the same returns flatter the likelihood, and persistence near 1 is poorly identified on short samples, so check forecasts out of sample. Gaussian innovations understate fat tails. Unlike `welford-stats` EWMA (one fixed decay, no long-run anchor), GARCH estimates the decay and the level it reverts to. Unlike `hmm-regimes`, vol here moves smoothly instead of switching between discrete states. Anything trading-related is paper-only research.
