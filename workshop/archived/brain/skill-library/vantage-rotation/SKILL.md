---
name: vantage-rotation
description: Rotate one text or plan through six vantages (goal, assumption, alternative, opponent, next, past) and report what each shows and which vantages are empty. Use this whenever Max wants one subject seen from all sides quickly and the blind vantage named. Pairs with parallax, metaphor-questions and blind-spot-sweep.
---

# vantage-rotation

A **vantage** lens that turns one subject through six seats in a fixed order: goal (what is this for?), assumption (what must be true?), alternative (what else could be done?), opponent (who or what pushes back?), next (what happens after?) and past (what came before?). For each seat it pulls the lines the subject itself offers. It names the EMPTY seats and scores how evenly the subject looks around (normalised entropy, where 1 means even over all six). For a plan, the last step counts as the goal and the first step as the next move.

## The tool (ships with this skill)

```
python vantage_rotation.py <text|plan> [--kind text|plan] [--json]
python vantage_rotation.py --selftest
```

```python
from vantage_rotation import apply
v = apply(["download the stock bars", "rebuild the cache", "tell Max the result"])
```

Example summary: `3/6 vantages covered; blind from ['assumption', 'alternative', 'opponent']; most lines face goal; balance 0.61`

## Uses and limits

- Vantages are found from marker words, so one line can face several seats, and an implicit assumption with no marker word is missed.
- An empty seat is a prompt to look, not proof that nothing is there.
