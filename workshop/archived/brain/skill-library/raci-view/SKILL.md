---
name: raci-view
description: Extracts actors and decide, execute, consult and inform verbs from each plan step and builds the RACI matrix, flagging steps with no owner, no decider or two deciders. Use this whenever Max writes a plan shared between sessions, jobs and himself. Pairs with session-roster, role-rotation, writer-pen and pov-core.
---

# raci-view

A VANTAGE lens of the point-of-view family (engine: pov-core). It re-reads a plan as an accountability matrix. In each step, the actor before the first verb takes that verb's role: decide = A, execute = R. An actor named after "ask" or "review" is Consulted, one named after "tell" or "post" is Informed, and one named after "approved by" is Accountable. Imperative steps with no subject belong to (unassigned). Three flags come out: steps nobody owns, steps nobody decides and steps with two bosses.

## The tool (ships with this skill)

```
python raci_view.py --selftest
python raci_view.py <file|text> [--json]
```
```python
from raci_view import apply, parse
v = apply(plan_lines); v["stats"]["flags"], v["stats"]["load"]
parse("we ask Max before the merge")     # -> {'we': {'R'}, 'Max': {'C'}}
```

Example: `[raci-view] (plan) RACI over 6 steps and 2 actors: 6 with no owner, 6 with no decider, 0 with two bosses; busiest (unassigned)`

## Uses and limits

- Verb and actor lists are English heuristics. Passive sentences and pronoun chains are often misread.
- "No decider" fires often, because most plans never say who decides. That is usually the finding.
- Reads plans and text.
