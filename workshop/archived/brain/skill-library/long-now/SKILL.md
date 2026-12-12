---
name: long-now
description: Projects small per-step rates (growth, decay, failure or cost per step) over 10, 100 and 1000 steps by compounding and shows where a tiny rate becomes a doubling, a halving or a near-certainty. Use this whenever Max dismisses a small percent per day, per run or per trade as negligible. Pairs with pov-core, fermi-estimate, kelly-sizing and logistic-growth.
---

# long-now

A **time / scale** lens that stretches one step into a thousand. It finds the per-step rates in a subject: percents and bps in a text, a `rate` opt, or a series (its mean step return, or its mean if it already holds returns). It compounds each rate two ways:
- GROWTH, `(1+r)^n`;
- an EVENT chance, `1-(1-|r|)^n`, the chance it has happened at least once.

It names the step where the rate doubles or halves the base, and where the event becomes 50 and 95 percent likely.

## The tool (ships with this skill)

`long_now.py` - pure stdlib on pov-core, selftest 7/7. Reads `text`, `plan` and `series`.

```
python long_now.py "costs are 5 bps per trade"
python long_now.py x --opt rate=0.001
python long_now.py --selftest
```
Example: `rate +0.0500%/step from '...maybe 5 bps...': growth x1.005 @ 10  x1.051 @ 100  x1.649 @ 1000; doubles in 1387 steps`

## Uses and limits

- Use it on fees, slippage, per-run failure rates, drift per day and churn per month.
- It assumes a constant, independent rate. The compounding is exact and the constancy is not. Real rates change and correlate.
- Text extraction keeps only % and bps numbers. A rate written as "0.0005" in words needs `--opt rate=`.
- Paper-only for trading costs and returns.
