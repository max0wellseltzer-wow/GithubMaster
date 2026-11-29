---
name: backtest-pbo
description: Estimate the Probability of Backtest Overfitting - how often the in-sample winner falls to the bottom half out of sample - from a table of returns for all trials. Use after a parameter search.
---

# backtest-pbo

`python -I -B scripts/pbo.py returns.csv [BLOCKS]`: rows are periods, columns are trials, with a header row.
Reshuffling blocks weakens time order, so use it beside walk-forward, not in its place. There is no universal safe level.

Parents: Bailey, Borwein, Lopez de Prado, Zhu x mutation culture. Source: https://papers.ssrn.com/abstract=2326253

Status: Tool: its selftest passes; its usefulness here is not yet measured.
