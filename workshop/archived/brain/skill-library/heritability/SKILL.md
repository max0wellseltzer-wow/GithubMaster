---
name: heritability
description: Split the variation of results run across several configurations and several environments (regimes, datasets, periods) into configuration (G), environment (E), their interaction (GxE) and noise with a balanced two-way ANOVA - F-tests with exact F p-values, variance components, broad-sense heritability H2 = Var(G)/Var(total) - and say plainly whether it is mostly the strategy, mostly the market regime, or depends on the regime. Use this whenever Max runs a grid of strategies or parameter sets over several regimes/periods/datasets and asks "is it the strategy or the market?", "does the ranking hold across regimes?", "how much of this is the config?", or wants to know if a winner is regime-specific (paper-only research). Pairs with regime-split, walk-forward-split, epistasis-scan, hmm-regimes and pbo-overfit.
---

# heritability

Seed: Max's nature-inspired prompt on genotype x environment. In quantitative genetics a trait's variation splits into genotype, environment, their interaction and noise, and broad-sense heritability H2 = Var(G)/Var(P) is the share the genes explain (Falconer & Mackay, *Introduction to Quantitative Genetics*). Here the genotype is a configuration (strategy, parameter set, model) and the environment is a regime, dataset or period. A large GxE term means "the best strategy depends on the regime". That is the plant breeder's crossover interaction, and it is the most common way a backtest winner fails out of sample.

## The tool (ships with this skill)

`heritability.py`, pure stdlib. Selftest 8/8: planted pure-G gives H2 92.5%, pure-E gives H2 0.4%, pure-GxE gives a GxE share of 96.1%.

```
from heritability import decompose, report, f_sf
rep = decompose([(config, regime, outcome), ...])   # every (config, regime) cell, same replicate count
print(report(rep))       # SS / df / F / p / variance share table, H2, GxE share, VERDICT, notes
rep["best_by_env"]       # the winner in each environment (several winners = crossover)
f_sf(F, d1, d2)          # F-distribution tail via a stdlib regularized incomplete beta
python heritability.py --csv runs.csv --g config --e regime --y sharpe
python heritability.py --selftest
```

- Verdicts: "mostly the strategy", "mostly the market regime", "it depends on the regime (strong GxE)", or "mostly noise" (nothing significant, or the leading component is under 20%).
- Replicates (seeds, bootstrap resamples, sub-periods inside a regime) let it separate GxE from noise. With one run per cell, G and E are tested against the GxE+noise residual and GxE is reported as not separable.
- Variance components use the random-effects expected mean squares, truncated at 0.

## Uses and limits

The design must be balanced: every configuration in every environment, with the same number of replicates. A missing cell or unequal replicates is rejected with a message, not silently imputed. The F-tests assume roughly normal, independent outcomes within cells. Overlapping periods or one shared price path across "replicates" make p-values too small, so use non-overlapping sub-periods. H2 describes THIS set of configurations and environments, and a different grid gives a different H2. A high H2 says the configurations differ. It does not say any of them makes money. Paper-only research; promote any winner through `forward-score`.
