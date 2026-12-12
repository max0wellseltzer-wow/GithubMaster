---
name: copula-dependence
description: Measure how two return series move together beyond one correlation number - Pearson vs Spearman vs Kendall tau, empirical lower/upper tail dependence (P(both in their worst q) for q = 1%..10%), the tail dependence a Gaussian copula with the same rank correlation would imply (simulated), and crash correlation on the worst-decile days against its Gaussian baseline. Use this whenever Max asks "do these crash together?", "is diversification real when it matters?", "does correlation go to 1 in a selloff?", builds a pair, hedge or two-asset portfolio, sees a correlation that looks too low or too high, or relies on a normal/correlation-only risk model (paper-only research). Pairs with cointegration, risk-parity, cov-shrinkage, evt-tail, hmm-regimes, drawdown-stats and bootstrap-ci.
---

# copula-dependence

Correlation is one number for the whole joint distribution. Two assets can show a modest 0.3 correlation and still crash together almost every time one of them crashes. Pearson is also thrown off by outliers and by any curved-but-monotone relationship, which rank measures (Spearman, Kendall) ignore. This tool separates the body of the relationship from its tails. It asks how often Y is in its worst q when X is in its worst q, and compares that with what a normal (Gaussian-copula) model with the same rank correlation would predict. If the lower tail sits far above that baseline, a correlation-based risk model will understate how bad joint losses get.

## The tool (ships with this skill)

`copula_dep.py`: pure stdlib, seeded, selftest 9/9.

```
from copula_dep import analyze, kendall_tau, tail_dependence
analyze(x, y, qs=(0.01, 0.025, 0.05, 0.10), n_sim=200000, crash_frac=0.10, seed=0)
# -> {pearson, spearman, kendall_tau, gaussian_rho_from_tau,
#     tails: [{q, n_tail, lower, upper, lower_ratio, upper_ratio, gaussian, lower_vs_gaussian, upper_vs_gaussian}],
#     crash: {n_crash_days, crash_corr, calm_corr, gaussian_crash_corr, gaussian_calm_corr}}
python copula_dep.py --selftest
python copula_dep.py data.csv --cols a,b [--q 0.01,0.05,0.1] [--sims 200000] [--seed 0]
```

- `lower` / `upper`: the conditional probability that both series are in their bottom (top) q, read from ranks. Under independence this is about q, so `lower_ratio = lower/q` is about 1.
- `gaussian`: the same probability under a Gaussian copula with rho = sin(pi*tau/2), simulated (checked against quadrature in the selftest). `lower_vs_gaussian` well above 1 means the left tail is fatter than a normal model allows.
- `crash_corr`: Pearson on days when EITHER series is in its worst `crash_frac`. Always read it against `gaussian_crash_corr`, which uses the same selection with the data's own margins. Selecting on "either is bad" makes the Gaussian baseline strongly NEGATIVE (-0.47 in the selftest). A raw crash correlation of 0.09 therefore means a lot more than it looks.
- Kendall tau-b runs in O(n log n) (Knight). Ties get average ranks. Inputs of different lengths, inputs shorter than 30, or inputs with NaN/inf are rejected.

Selftest headlines: independent series give tail ratios of 0.80 to 1.05. A shared-crash pair (tau 0.14) has lower 0.50 vs upper 0.08 vs Gaussian 0.12 at q=5%. Kendall fast equals brute force on 30 tied datasets. Pearson goes from 0.70 to 0.27 under exp() while the rank measures don't move.

## Uses and limits

- Use it to check whether a hedge or diversifier still works on bad days, to compare a pair's tails before trusting a correlation-based risk number, and to choose between a normal and a fat-tail model (`evt-tail`).
- Tails have few observations. At q=1% with 1,000 days there are only 10 tail days, and the report adds a warning below 20. Prefer q of 5% to 10% and put intervals on it with `bootstrap-ci`.
- This is in-sample description, not a forecast. Tail dependence moves with regime (`hmm-regimes`, `regime-split`), and calm-period estimates understate crash behaviour.
- It only handles two series. For a portfolio, run it pairwise on the largest exposures.
- Paper-only research. Nothing here places or sizes a trade.
