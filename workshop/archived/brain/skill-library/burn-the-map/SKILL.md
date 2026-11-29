---
name: burn-the-map
description: Ignores the plan and extracts only the actions a log shows were done, then lists plan steps with no trace and actions nobody planned. Use this whenever Max asks what really happened in a session or job versus what was planned. Pairs with promise-ledger, receipt-report, session-ledger and pov-core.
---

# burn-the-map

An OBLITERATE lens of the point-of-view family (engine: pov-core). The plan is burned. Only the log speaks. Each line is an action (a command, a done marker or a past-tense verb), an intent (will, should, todo, next) or neither. Give it the plan as well and it lists the planned steps the log never touches and the actions nobody planned.

## The tool (ships with this skill)

```
python burn_the_map.py --selftest
python burn_the_map.py <log.txt|text> [--opt plan=PLAN.md] [--json]
```
```python
from burn_the_map import apply
v = apply(log_text, plan=plan_text); v["stats"]["untraced"], v["stats"]["unplanned"]
```
Example: `[burn-the-map] (text) the log shows 4 actions taken; 1 of 5 lines are still intent; 2 of 3 plan steps traced`

## Uses and limits

- A line that says it was done is not proof it was done. The lens reads what the log claims. Pair it with receipt-report for the proof.
- Plan steps are matched to actions by shared word stems. A step done under other words shows as "no trace".
- Verb detection is heuristic: -ed forms plus an irregular-past list, minus need/speed/seed and similar words.
