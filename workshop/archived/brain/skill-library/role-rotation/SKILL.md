---
name: role-rotation
description: Cycles each actor through each role in Latin-square rotations and lists the actor-role pairs that break, the most robust rotation and the irreplaceable actors. Use this whenever Max assigns sessions, strategies or people to jobs and wants to know who could cover for whom. Pairs with keystone-find, last-one-standing, session-roster and pov-core.
---

# role-rotation

A PLURAL lens of the point-of-view family (engine: pov-core). Every actor is tried in every role. A role is a numeric column, and an actor's fit is its z-score there. A pair breaks when the fit falls below a floor. Latin-square rotations (actor i takes role i+r) are scored by their breaks. The lens names the most robust rotation, the roles only one actor can hold, and the actors with no safe role.

## The tool (ships with this skill)

```
python role_rotation.py --selftest
python role_rotation.py <items.json|table.csv> [--opt roles=sharpe,drawdown --opt floor=-0.5] [--json]
```
```python
from role_rotation import apply
v = apply(rows, floor=-0.5); v["stats"]["sole"], v["stats"]["best_rotation"]
```
Example: `[role-rotation] (items) 5 of 15 actor-role pairs break; best rotation r=1 has 0 breaks; 0 roles hang on one actor`

## Uses and limits

- Fit is relative (a z-score within this group). An actor can be "fine" in a weak group and still unfit in absolute terms.
- Only Latin-square rotations are scored, not every assignment. With many actors, the best possible assignment may be better than the best rotation.
- Strategy-to-role assignments are paper-only.
