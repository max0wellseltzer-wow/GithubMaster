---
name: ablation-ladder
description: Removes plan steps one rung at a time and keeps each removal that leaves the goal reachable through its needs, reporting the minimal plan and the removable steps. Use this whenever Max writes a multi-step plan and wants to know which steps the goal truly needs. Pairs with minimal-genome, means-ends-swap, upstream-view and pov-core.
---

# ablation-ladder

An OBLITERATE lens of the point-of-view family (engine: pov-core). It knocks plan steps out one rung at a time, cheapest-to-lose first (fewest users, most upstream support), and keeps each removal that still lets the goal be reached through its declared needs. What is left is a short plan; every rung says why a step stayed or went.

## The tool (ships with this skill)

```
python ablation_ladder.py --selftest
python ablation_ladder.py <plan.txt|items.json> [--opt goal=NAME] [--json]
```
```python
from ablation_ladder import apply
v = apply([{"name": "data"}, {"name": "cache", "needs": ["data"]}, {"name": "report", "needs": ["cache|docs"]}, {"name": "docs"}], goal="report")
v["stats"]["minimal"], v["stats"]["removable"]
```
Needs: items carry `needs` (a list or a comma string; `"a|b"` means either one). A plain plan gets needs from shared word stems with an earlier step.

Example: `[ablation-ladder] (plan) minimal plan keeps 1 of 6 steps toward 'tell Max the result'; 5 removable`

## Uses and limits

- Greedy: with nested alternatives it finds a short plan, not a proven minimum.
- Plain-text plans link steps only by shared stems; a plan whose steps share no words reports "no step names a need", which is a finding about the plan's wording, not proof the steps are useless. Give items with `needs` for a real answer.
- Cycles and unknown goals are refused.
