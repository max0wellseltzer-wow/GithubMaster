---
name: drawdown-stats
description: Compute the risk numbers of an equity curve or return series - max drawdown with its peak/trough, longest time underwater, recovery time (None if never recovered), current drawdown, CAGR, annualized vol, Sharpe, Sortino and Calmar - with undefined ratios reported as None, not infinity. Use this whenever Max evaluates a strategy/backtest/portfolio, asks how bad the worst loss was, how long it stayed underwater, how risk-adjusted the return is, or compares strategies on drawdown rather than return alone. Pairs with kelly-sizing, bootstrap-ci and signal-nulls.
---

# drawdown-stats

Return alone hides how painful a strategy is to live with. Two strategies with the same CAGR can differ completely: one dips 10% and recovers in a month, the other falls 45% and stays underwater for two years. This reports the numbers that capture that pain, and it refuses to invent a value when a ratio is undefined. With no down periods, Sortino is None, not infinity.

## The tool (ships with this skill)

`drawdown.py` - pure stdlib, selftest 8/8:

```
from drawdown import equity_from_returns, drawdown_stats
drawdown_stats(equity_from_returns(daily_returns), periods_per_year=252)
# -> {max_drawdown, mdd_peak_index, mdd_trough_index, mdd_recovery_periods, longest_underwater_periods,
#     current_drawdown, cagr, ann_vol, sharpe, sortino, calmar}
python drawdown.py --selftest   # 130 -> 80 = -38.46%; an unrecovered drawdown reports None
```

## Reading it honestly

`periods_per_year` must match the data (252 for daily stocks, 365 for daily crypto, 52 for weekly). Sharpe here assumes a zero risk-free rate and uses no cost model, so charge costs before trusting it. One backtest path is one sample: put a confidence interval on Sharpe or drawdown with `bootstrap-ci`'s block bootstrap, and test whether the edge is real with `signal-nulls`. A max drawdown you lived through once says little about the next one.
