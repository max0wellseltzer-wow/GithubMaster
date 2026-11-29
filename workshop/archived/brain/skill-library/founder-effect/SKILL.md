---
name: founder-effect
description: Check whether a conclusion hangs on the earliest data - recompute a statistic (mean return, Sharpe, trend slope, or any function of the series) after dropping the first 5/10/20/30% and after dropping each early block, compare every move with dropping the same-size window elsewhere, and call it ROBUST, FOUNDER-DRIVEN (early data sets the sign or the size) or FRAGILE-EVERYWHERE (the sign was never firm). Use this whenever Max has a backtest or series result and asks "is this just the first few months?", "does the edge survive without the 2020 crash / the launch period?", "is the early history driving this?", or before trusting a full-history mean, Sharpe or slope (paper-only research). Pairs with walk-forward-split, regime-split, changepoint, bootstrap-ci and drawdown-stats.
---

# founder-effect

Seed: Max's nature-inspired prompt on the founder effect. Mayr (1942) described it: when a few founders start a population, chance features of those few individuals become fixed in all their descendants. A backtest has founders too. One early crash, launch-period rally or illiquid first year can set the sign of the whole-history mean return, and every later slice of the data inherits it.

## The tool (ships with this skill)

`founder.py`, pure stdlib. Selftest 8/8: a planted early boom (5% of data at +3) makes the full mean +0.091, and dropping the first 5% flips it to -0.046, which is called FOUNDER-DRIVEN. The same boom placed at the end is not called founder-driven. A stationary series is called ROBUST, with a worst early move of +0.028 on a baseline of +0.065.

```
from founder import founder_check, report, STATS
rep = founder_check(returns, stat="mean")   # "sharpe", "slope", or any callable(list) -> float
print(report(rep))       # each trim/block drop: value, move, SIGN FLIP, beyond null; then VERDICT
python founder.py --csv data.csv --col ret --stat sharpe
python founder.py --selftest
```

- The null is the core of the method. Dropping 30% of any data moves a statistic, so each early drop is compared with dropping a same-length contiguous window at every later position. Early data only counts as special if it moves the statistic more than all of those other windows do.
- FOUNDER-DRIVEN: an early drop flips the sign while other windows rarely flip it (under 20%), or an early drop goes beyond the null's maximum. FRAGILE-EVERYWHERE: the sign flips for 20% or more of the other windows too.

## Uses and limits

Nine early drops are tested against one null, so a borderline series can be called FOUNDER-DRIVEN by chance. Read the table and look at how far beyond the null the moves go. The series needs at least 4 x blocks points and no NaN. Clean it with `data-hygiene` first. This checks only the start of the history. For breaks in the middle use `changepoint` or `regime-split`, and for uncertainty about the full-sample number use `bootstrap-ci`. A ROBUST call means the start of the history is not driving the result. It does not mean the result will hold in the future. Paper-only research.
