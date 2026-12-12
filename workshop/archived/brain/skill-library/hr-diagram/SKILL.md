---
name: hr-diagram
description: Hertzsprung-Russell diagram for any items - plot them by two properties, fit the main sequence robustly (Theil-Sen line, optional log axes), score each item's robust residual z (median/MAD) and classify MAIN SEQUENCE, GIANT (far above the band) or DWARF (far below), listing the outliers. Use this whenever Max compares items on two properties and asks which ones break the usual relation - strategies by Sharpe vs turnover, skills by size vs selftest count, stocks by volatility vs volume, costs vs size - or wants the normal band plus the exceptions. Pairs with allometry, influence-lens and gravity-cluster.
---

# hr-diagram

Method: **the Hertzsprung-Russell diagram** (Ejnar Hertzsprung 1911, Henry Norris Russell 1913). When stars are plotted by luminosity against colour/temperature, most fall on one diagonal band, the main sequence. Giants sit far above it and white dwarfs far below. The band is the normal relation, and the stars off it are the physically different ones. Here the band is fitted with a **Theil-Sen line**: the slope is the median of all pairwise slopes and the intercept is the median of y − b·x. It tolerates roughly 29% outliers (breakdown point, from memory - verify), while least squares tolerates none. Each residual becomes a robust z = (r − median r) / (1.4826 · MAD), where 1.4826 makes MAD estimate a normal sd (from memory - verify). |z| > k (default 3) classifies an item as GIANT or DWARF.

## The tool (ships with this skill)

`hr_diagram.py`, pure stdlib, selftest 6/6 in under 1 s:

```
from hr_diagram import classify, report
res = classify(names, xs, ys, k=3.0, logx=False, logy=False)
print(report(res, xlabel="turnover", ylabel="sharpe"))
res["giants"], res["dwarfs"]          # sorted by |z|, each {name, x, y, resid, z, class}
python hr_diagram.py --selftest
```

- Log axes fit a power law, as astronomers plot luminosity (log-log slope = exponent).
- Above ~630 items, pairwise slopes are subsampled (200k pairs, seeded).
- If over half the points sit exactly on the line (MAD = 0), the scale falls back to the mean absolute deviation, so an off-line point is still flagged.
- The selftest recovers slope 2 with 3 planted giants and 2 planted dwarfs flagged exactly. Under 25% one-sided contamination, Theil-Sen stays near 2 while OLS is dragged off by more than 0.5. A log-log power law shows no false flags. Bad input raises (ragged, inf, log of 0, all-equal x).

## Uses and limits

- Strategies by turnover vs Sharpe: a GIANT has more Sharpe than its turnover predicts, so check it for a lookahead bug before you celebrate. Skills by size vs selftest count: a DWARF is under-tested for its size. Stocks by volume vs volatility: off-band names are the ones whose liquidity behaves differently.
- It fits one straight band (in the chosen axes). A curved main sequence needs a transform (log, rank) first, or the bend shows up as false giants and dwarfs.
- With many items, some exceed |z| > 3 by chance (about 0.3% of a normal sample). Treat flags as leads, and use influence-lens or a null before acting on them.
- A GIANT is unusual, not good. The diagram finds what differs, not why.
