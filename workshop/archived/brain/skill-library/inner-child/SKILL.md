---
name: inner-child
description: Reframes a plan or task as a game with rules, a points table, a win condition and a lose condition derived from its steps. Use this whenever Max faces a dull checklist and wants it turned into a scored game. Pairs with effort-relief, quota-prompt, chess-ladder and pov-core.
---

# inner-child

A PERSONA lens of the point-of-view family (engine: pov-core). A child sees a chore as a game if it has levels, points and a way to win. This lens turns each plan step into a level: points scale with the step's content words, steps with an irreversible verb (land, push, merge, delete, send, tell...) become one-life BOSS levels worth triple, a step that names something an earlier step made is LOCKED until that level is cleared, and back-to-back steps on the same object form a COMBO. It writes the win condition, the lose conditions and a par score.

## The tool (ships with this skill)

```
python inner_child.py --selftest
python inner_child.py <plan file|text> [--json]
```
```python
from inner_child import apply
apply(["build the cache", "score the cache", "push the cache"])["stats"]  # max_score 60, bosses [3], par 3
```
Example: `Level 5: land the change on main - 60 pts [BOSS (one life)]`

## Uses and limits

- The unlock rules come from shared nouns, so two steps that share a generic word ("result") get a false dependency.
- Points measure wording length, not real effort.
- It reframes the plan. It does not check that the plan is right (ablation-ladder, means-ends-swap do that).
