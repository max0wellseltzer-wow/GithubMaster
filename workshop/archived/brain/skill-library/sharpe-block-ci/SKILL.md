---
name: sharpe-block-ci
description: Put a confidence interval on a Sharpe ratio with a block bootstrap, keeping runs of returns together. Use when a Sharpe is reported with no uncertainty.
---

# sharpe-block-ci

`python -I -B scripts/ci.py FILE.csv COL [BLOCK=20] [PERIODS=252]`. Resamples 2,000 times, seed 7.

Parents: G2's reported CIs x purged cross-validation's concern with time order

Status: Tool: its selftest passes; its usefulness here is not yet measured.
