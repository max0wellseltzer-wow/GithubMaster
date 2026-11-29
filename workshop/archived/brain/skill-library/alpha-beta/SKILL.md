---
name: alpha-beta
description: Regress a strategy's returns on a benchmark, giving beta, alpha and alpha's t-value. Use when a rule beats a market but may simply hold riskier things.
---

# alpha-beta

`python -I -B scripts/ab.py FILE.csv STRATEGY_COL BENCH_COL [PERIODS_PER_YEAR=252]`.

Parents: Traps E5 and X9

Status: Tool: its selftest passes; its usefulness here is not yet measured.
