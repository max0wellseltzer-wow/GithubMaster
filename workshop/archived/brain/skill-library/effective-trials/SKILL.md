---
name: effective-trials
description: Count how many INDEPENDENT tries a search really made - the participation ratio N^2 / sum(c_ij^2) of the correlation matrix of the candidates' returns (or of any set of series), so a deflated Sharpe, a Bonferroni count or an "effective breadth" of markets charges what was really tried. Use whenever a grid, an evolution or a family of variants produced many near-copies (560 grid rows were worth 5.5 trials on 2026-11-07), or when asking how many independent markets a universe is worth (38 Kraken markets were worth 3.4). Pairs with deflated-sharpe, dsr-after-trials, finder-tries-counter and correlated-null.
---

# effective-trials

Many tries are not many independent tries. Ninety SMA-cross rows that differ by one bar of window are nearly one try.
Charging all 90 makes a deflated Sharpe far too harsh, and charging 1 makes it far too kind.

The participation ratio of the correlation matrix C of the tries' return series measures what was really tried:

    N_eff = (sum of eigenvalues)^2 / (sum of squared eigenvalues) = N^2 / sum_ij c_ij^2

It is N for independent series and 1 for identical ones, and it weighs clusters by size: five near-copies plus one
independent series count as about 1.4, not 2, and needs no eigen-decomposition (trace C = N; trace C^2 =
sum of squared entries).

## The tool (ships with this skill): `effective_trials.py`, pure stdlib, selftest 4/4

```
from effective_trials import effective_trials
effective_trials(columns)            # list of equal-length return series -> N_eff
python effective_trials.py --selftest
```

## Uses and limits

- Print the deflated Sharpe at BOTH counts (raw N and N_eff). Choosing the count after seeing results is a forking
  path: calibrate the gate that uses it on a matched null (`correlated-null`) before believing it.
- The same number is the effective breadth of a universe of markets: Grinold's fundamental law runs on it.
- Rows with zero variance are dropped. Short series give noisy correlations, so use at least a few hundred
  observations.
- Measured on 2026-11-07 (`wild/runs/2026-11-07/`): 560 template rows were 5.5 trials; 38 Kraken weekly markets were
  3.38 markets.
