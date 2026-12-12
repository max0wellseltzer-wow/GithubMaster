---
name: counterfactual-view
description: Splits each causal claim into cause and effect and writes the what-if-the-cause-had-not-happened pair, with the rival causes the text itself names. Use this whenever Max hears a because-story about why something worked or broke. Pairs with swap-cause-effect, falsifier-view, devils-advocate and pov-core.
---

# counterfactual-view

A TIME lens of the point-of-view family (engine: pov-core). It rewinds to the moment of each cause and removes it. Every causal claim (because, due to, so, therefore, led to, if-then) is split into cause and effect. A compound cause ("X and Y") becomes one counterfactual per part, so you can ask which part was needed. The lens also lists rival causes the same text gives for the same effect, and witness sentences where the effect appears without the cause.

## The tool (ships with this skill)

```
python counterfactual_view.py --selftest
python counterfactual_view.py <file|text> [--json]
```
```python
from counterfactual_view import apply
[f["what"] for f in apply("postmortem.md")["findings"]]
```
Example: `s0 if NOT (the backtest Sharpe was 3.4) - would 'We will obviously launch the new screener next week' still happen?`

## Uses and limits

- Clause splitting is regex on connectors, so nested or implicit causation ("the outage cost us a day") is missed.
- Rivals and witnesses are matched on shared content words. They show where to look, not proof that the effect has another cause.
- Paper-only for trading claims: it frames the question and runs nothing.
