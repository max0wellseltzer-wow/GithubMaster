---
name: rank-stats
description: Average ranks (ties share the mean rank), Pearson, Spearman and Kendall tau-b (O(n log n), ties handled) in pure stdlib, returning None instead of a fake number when the answer is undefined (n < 3, constant input). Use this whenever Max needs a rank or linear correlation, an IC, "do these two orderings agree?", or ranks with ties done right. Split out of ic-decay and copula-dependence (both now import it); seasonality-test keeps its own tie-free variant.
---

# rank-stats

Rank both series, giving tied values the average of the ranks they span. Spearman is the Pearson correlation of those ranks. Kendall tau-b counts concordant minus discordant pairs, corrected for ties. It uses Knight's merge-sort algorithm, so it runs in O(n log n).

## The tool (ships with this skill)

`rank_stats.py` - pure stdlib, selftest 7/7:

```
from rank_stats import rank, pearson, spearman, kendall_tau_b
rank([3, 1, 3])          # [2.5, 1.0, 2.5]
pearson(x, y)            # None if n < 3 or a constant input
spearman(x, y)           # pearson(rank(x), rank(y))
kendall_tau_b(x, y)      # None if n < 2 or a constant input
```

A length mismatch raises ValueError.

## Uses and limits

- ic-decay re-exports `rank`, `pearson` and `spearman` from here. copula-dependence uses `rank` and wraps `kendall_tau_b`, keeping its raise-on-constant contract.
- copula-dependence keeps its own `pearson` and `spearman`. They raise on zero variance and use `sum()`, which in Python 3.12+ uses compensated summation and differs in the last bits. seasonality-test keeps `_spearman`, which uses ordinal ranks and the 1-6Σd² formula and is wrong under ties.
- A NaN anywhere in the input returns None (NaN has no order; 2026-10-16, found by probe-kit). Filter NaN out first if you want a number. Check for None before using the result.
- A correlation describes the sample it was computed on. Significance needs a test, such as bootstrap-ci or signal-nulls.
