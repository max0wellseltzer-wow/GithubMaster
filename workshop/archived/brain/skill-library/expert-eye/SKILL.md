---
name: expert-eye
description: Flag the hand-waves an expert reviewer would challenge (hedges, intensifiers, unquantified comparisons, stats without sample size, absolutes) and write the challenge. Use this whenever Max is about to send a claim or result to a sharp reader and wants the weak spots first. Pairs with doubt-mind, numbers-pass and beginners-eye.
---

# expert-eye

A **persona** lens that reads as a sharp domain reviewer. It flags each hand-wave they would stop on and writes the question they would ask. The categories are:

- hedges (maybe, somehow, etc);
- intensifiers that replace evidence (obviously, clearly);
- comparisons with no number (better, fast, small);
- absolutes (never, always);
- unnamed authorities (they say);
- performance stats with a number but no sample size, period, cost or out-of-sample marker;
- single-cause "because" leaps.

It reports the hand-wave density per sentence and the worst sentence.

## The tool (ships with this skill)

```
python expert_eye.py <file|text> [--json]
python expert_eye.py --selftest
```

```python
from expert_eye import apply
v = apply("We will obviously launch because the backtest Sharpe was 3.4.")
```

Example finding: `s1 stat without sample: 'Sharpe' with a number but no sample size, period or out-of-sample marker -> expert asks: over how many trades, which years, after costs, in or out of sample?`

## Uses and limits

- It works from word lists, so it finds hand-wave wording, not wrong numbers. Use numbers-pass to check the numbers.
- A comparison that carries a number anywhere in its sentence is let through.
- Paper-only where the text is about trading results.
