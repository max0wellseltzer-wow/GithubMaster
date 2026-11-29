---
name: night-vision
description: Amplifies faint low-count rates with beta-binomial empirical Bayes shrinkage so small samples can be compared, and reports how ranks move after shrinkage. Use this whenever Max compares hit rates or win rates where some rows have only a handful of trials. Pairs with bootstrap-ci, winners-curse, rank-stats and pov-core.
---

# night-vision

An EPISTEMIC lens of the point-of-view family (engine: pov-core). A rate built on 3 trials is a faint signal, and in raw form it looks as bright as a rate built on 300. The lens fits a Beta prior to all rows by method of moments, then shows each row's rate shrunk toward the pooled rate. A row's own data gets the weight n / (n + a + b), so small rows move far and big rows barely move. It reports how much each row's rank changes.

## The tool (ships with this skill)

```
python night_vision.py --selftest
python night_vision.py <items.json|table.csv> [--opt k=wins --opt n=trials] [--opt rate=COL --opt n=COL_OR_NUMBER] [--json]
```
```python
from night_vision import apply
v = apply([{"name": "lucky", "wins": 3, "trials": 3}, {"name": "solid", "wins": 70, "trials": 100}, ...])
v["stats"]["leader"], v["stats"]["rank_movers"]
```
Example: `[night-vision] (items) no between-row signal beyond binomial noise: every row shrinks to the pooled 0.606 (wins/trials)`

## Uses and limits

- The k and n columns are found automatically (a pair with 0 <= k <= n and n >= 1, with names like wins/trials preferred) or set by hand. Rows with k > n are refused.
- The prior uses method-of-moments estimates. With 3-5 rows it is crude, and when the rows differ by less than binomial noise, every row shrinks all the way to the pooled rate.
- Each row gets a posterior sd, not an exact interval. Win rates on trading data are paper-only research.
