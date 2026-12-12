---
name: smell-test
description: Flags too-good-to-be-true markers in a text or table such as Sharpe above 3, a 100 percent win rate, never lost, zero drawdown or guaranteed. Use this whenever Max reads a backtest claim, vendor pitch or result note that sounds too good. Pairs with deflated-sharpe, pbo-overfit, skeptic-eye and pov-core.
---

# smell-test

A SENSE lens of the point-of-view family (engine: pov-core). An experienced trader smells a bad backtest before checking it. This lens encodes that nose: Sharpe or Sortino above 3, win rate of 80 percent or more, profit factor above 3, annual return above 100 percent, "100 percent", never lost, zero drawdown, guaranteed or risk-free, a straight-line equity curve. On a table it checks columns by name and flags zero drawdown next to a positive return. Every flag names the usual cause and carries smell points (3 almost never real, 2 rare, 1 check).

## The tool (ships with this skill)

```
python smell_test.py --selftest
python smell_test.py <file|text|items.json> [--json]
```
```python
from smell_test import apply
apply("vendor_pitch.txt")["stats"]["verdict"]   # SMELLS / check it / no smell
```
Example: `[3] sharpe 3.8 in "We got a 92% win rate and Sharpe ratio of 3.8, never had a l" - overfitting or look-ahead; live Sharpe above 2 is rare`

## Uses and limits

- Paper-only. A smell is a reason to check (deflated-sharpe, pbo-overfit, backtest-verdict), not a verdict.
- Numbers are read only when they sit right after (or, for win rate, right before) the metric name. "Sharpe, net of costs, came to 3.5" is missed.
- Quiet fraud has no markers. "no smell" does not mean clean.
