---
name: child-why-chain
description: Build a five-why chain from a text's central claim using its own because-clauses and stop when an answer becomes circular or unsupported. Use this whenever Max wants to see how deep the reasoning of a claim actually goes. Pairs with smuggled-premise, doubt-mind and alien-anthropologist.
---

# child-why-chain

A **persona** lens that asks "why?" like a five-year-old, up to five times, and accepts answers only from the text itself. The central claim is the longest sentence with a causal marker, or the one you pick. Each answer is the claim's because-clause, or the because-clause of the sentence whose main clause best restates the current link. The chain stops for one of three reasons:

- **CIRCULAR:** an answer restates an earlier link;
- **UNSUPPORTED:** the text gives no further reason;
- **five whys reached.**

The depth is how far the reasoning really goes.

## The tool (ships with this skill)

```
python child_why_chain.py <file|text> [--opt claim=SENTENCE_NO] [--json]
python child_why_chain.py --selftest
```

```python
from child_why_chain import apply
v = apply("We trust the model because the model is reliable. The model is reliable because we trust the model.")
```

Example summary: `the claim's reasoning goes 1 why(s) deep; stopped: UNSUPPORTED at why #2: the text gives no reason for 'the backtest Sharpe was 3.4 and it never lost'`

## Uses and limits

- Clause matching is content-word overlap, a heuristic. A reason phrased with different words is missed, and the chain then stops as UNSUPPORTED.
- It finds causal markers (because, since, due to, given that), not implicit reasoning.
- A deep chain is not a true chain. It shows only how far the text explains itself.
