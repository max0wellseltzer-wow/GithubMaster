---
name: hmm-regimes
description: Detect hidden market regimes (calm vs turbulent, up vs down) with a Gaussian hidden Markov model fit by Baum-Welch - regime means, variances and sticky switching probabilities - with two readouts kept strictly apart - Viterbi (whole-series, descriptive, uses the future) and filtered probabilities (causal, data-up-to-t only, the only one fit for a signal). Use this whenever Max asks what regime the market is in, wants volatility/trend regimes, regime switching, a regime filter for a strategy, or to segment history into states. Pairs with changepoint, hurst and signal-nulls.
---

# hmm-regimes

A hidden Markov model assumes an unseen regime drives the series. The regime persists for a while, then switches, and each regime produces values from its own distribution. Fitting one recovers each regime's average, its spread, and how sticky it is.

The model hides a classic look-ahead trap, and this skill keeps the two readouts apart:
- **`viterbi()`** gives the most likely regime path using the WHOLE series, future included. That's fine for describing history. Used as a trading signal it's look-ahead: every backtest built on it will look great and be fake.
- **`filtered_probs()`** gives P(regime at t | data up to t only). It's causal, and the selftest proves that adding future data never changes a past value. It's the only readout to use for a signal.

## The tool (ships with this skill)

`hmm.py` - pure stdlib (log-space Baum-Welch), selftest 6/6:

```
from hmm import fit, viterbi, filtered_probs
m = fit(returns, k=2, iters=60)     # -> {means, vars, trans, start, loglik_history}; state 0 = lowest mean
filtered_probs(returns, m)          # causal regime probabilities - use THESE for signals
viterbi(returns, m)                 # descriptive history only
python hmm.py --selftest   # recovers means -1.05/+1.07, stay-prob 0.96/0.98, 99.8% labeling; EM never decreases
```

## Honesty rules

Even with filtered probabilities, the parameters themselves are fit on the whole sample. A clean backtest refits on data up to each point, or fits on a training window and applies the model forward (`pre-register` + `forward-score`). More regimes always fit better in-sample, so prefer k=2 or 3 unless the extra regime clearly earns its place. A regime label is a description, not an edge. Test any regime-conditioned strategy with `signal-nulls`.
