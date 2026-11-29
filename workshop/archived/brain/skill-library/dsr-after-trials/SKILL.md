---
name: dsr-after-trials
description: Compute the Deflated Sharpe Ratio - the chance a best Sharpe beats what luck would give after N trials, allowing for skew and fat tails. Use when reporting the best row of any search.
---

# dsr-after-trials

`python -I -B scripts/dsr.py SR T N SR_VARIANCE [SKEW] [KURT]`: per-period Sharpe, return count, trials, variance of the trials' Sharpes.
Count trials honestly with `all-folder-tries`. Output above 0.95 is the usual bar, and it is not proof of an edge.

Parents: Bailey and Lopez de Prado x all-folder-tries. Source: https://www.tradinginterview.com/courses/machine-learning/lessons/backtest-overfitting-and-the-deflated-sharpe-ratio/

Status: Tool: its selftest passes; its usefulness here is not yet measured.
