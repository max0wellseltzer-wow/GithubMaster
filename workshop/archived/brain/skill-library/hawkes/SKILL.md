---
name: hawkes
description: Model bursty, self-exciting event streams with a univariate Hawkes process (exponential kernel) - seeded Ogata-thinning simulation, exact log-likelihood, MLE fit of mu/alpha/beta by a built-in Nelder-Mead with alpha<beta enforced, branching ratio alpha/beta (the share of events triggered by earlier events), and a time-rescaling KS goodness-of-fit check. Use this whenever Max has timestamps of trades, orders, halts, news, liquidations, alerts or errors and asks "do these cluster?", "does one event trigger more?", "how much of the activity is reflexive vs exogenous?", "is this just Poisson?", wants a realistic synthetic burst generator, or sees volatility or volume arrive in waves (paper-only research). Pairs with changepoint, garch-vol, event-scheduler, monte-carlo-paths, signal-nulls and safe-bulk-edit (viral_spread).
---

# hawkes

In a Poisson process, events arrive independently at a steady rate. In a Hawkes process, every event temporarily raises the chance of more: trades trigger trades, liquidations trigger liquidations. The branching ratio n = alpha/beta is the average number of follow-on events each event causes. With n near 0 the stream is exogenous noise. With n near 1 most activity is reacting to itself, and at n >= 1 the process explodes. The fit says how reflexive a stream is, and the time-rescaling test says whether the model actually describes it.

## The tool (ships with this skill)

`hawkes.py` - pure stdlib, selftest 7/7, about 18 s:

```
from hawkes import simulate, loglik, fit, rescaled_gaps, ks_exp1
ts = simulate(mu=0.5, alpha=0.8, beta=1.2, T=4000, seed=1)
f = fit(ts, T=4000)            # {"mu","alpha","beta","n","loglik","stationary_rate",...}
D, p = ks_exp1(rescaled_gaps(ts, f["mu"], f["alpha"], f["beta"], 4000))
python hawkes.py --selftest
python hawkes.py --times times.txt --T 1000      # one sorted timestamp per line
# true n 0.667 -> fitted 0.664; Poisson data -> n 0.054; KS p 0.879 (Hawkes fit) vs 3.8e-135 (Poisson fit to the same data)
```

- Intensity is `mu + sum alpha*exp(-beta*(t - t_i))`. `1/beta` is the memory time scale. The stationary rate is `mu/(1-n)`.
- Timestamps must be sorted and inside [0, T]. Parameters with alpha >= beta (explosive) are rejected.
- The KS test checks whether the compensator gaps look like Exp(1). A p-value below 0.05 means the model misses structure, such as a time-of-day rate, a regime change or a second time scale.
- The fit uses three Nelder-Mead restarts plus a polish pass. Each likelihood evaluation is O(events), so expect a few seconds for every ~5k events.

## Uses and limits

Use it to separate exogenous from self-excited activity, to find the memory time scale of bursts, and to simulate realistic bursty arrivals for stress tests. Its limits: one kernel shape (exponential) and one stream (no cross-excitation between, say, buys and sells). A constant baseline mu means intraday seasonality or a regime shift will show up as fake excitation and inflate n. Remove seasonality first, or split at breaks found with `changepoint`, then refit. Tied timestamps (zero gaps) get treated as instant self-excitation, so jitter or aggregate them. With little data, n and beta are noisy, so refit on simulated data from the fitted parameters to see how much they move. A high n does not tell you the direction of the next move. Paper-only research.
