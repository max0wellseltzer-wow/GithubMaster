---
name: regulator-eye
description: Find claims that would trip compliance language (guarantees, risk-free, promissory performance, unlabelled hypothetical backtests, missing disclaimers) and rate their severity. Use this whenever Max writes anything about returns or strategies that someone outside could read. Pairs with paper-only, source-labels and expert-eye.
---

# regulator-eye

A **persona** lens that reads like a compliance reviewer. It flags wording in five classes:

- **HIGH:** guarantee or promissory language (guaranteed, risk-free, can't lose), and predictions of performance ("will double", "expect 20%").
- **MED:** absolute track records ("it never lost"), and unnamed testimonials ("they say").
- **LOW:** superlatives.

It then checks the whole text for the disclaimers its numbers need. Any performance figure needs a past-performance statement, and any backtest must be labelled hypothetical or simulated. It returns a severity score and a verdict: clean wording, needs edits, or would not pass review.

## The tool (ships with this skill)

```
python regulator_eye.py <file|text> [--json]
python regulator_eye.py --selftest
```

```python
from regulator_eye import apply
v = apply("This fund is risk-free and will double your money.")
```

Example finding: `HIGH backtest results in s[1] are not labelled hypothetical or simulated`

## Uses and limits

- This is a wording screen, not legal advice, and it knows no specific jurisdiction's rules.
- It finds trigger phrases. A misleading claim made in neutral words passes.
- Paper-only: everything in this workspace about strategies is research, and this lens helps keep it worded that way.
