---
name: exchange-places
description: Ranks items by a composite or a given score, swaps two items' attribute values one at a time and reports dominance violations and the hinge attributes whose swap flips the order. Use this whenever Max ranks strategies or skills and wants to know if the ranking logic is consistent. Pairs with rank-lens, last-one-standing, symmetry-variants and pov-core.
---

# exchange-places

A **mutate** lens: two items trade places on one attribute at a time, and the lens watches whether the ranking follows. In composite mode (a weighted sum of direction-signed z-scores) it counts which attribute exchanges flip which pairs. The attribute that flips the most pairs is the ranking's hinge. With a given score column it checks the ranking logic itself. DOMINANCE means an item at least as good on every attribute is scored lower. NAME EFFECT means identical attributes get different scores.

## The tool (ships with this skill)

`exchange_places.py` - pure stdlib on pov-core, selftest 7/7. Reads `items` and `table`. Options: `--opt score=col` (audit a given ranking), `--opt lower=a,b` (lower-better columns; default by name: drawdown, turnover, cost, vol...), `--opt weights=a:2,b:1`.

```
python exchange_places.py strategies.json
python exchange_places.py ranked.csv --kind table --opt score=total
python exchange_places.py --selftest
```
Example (shared probe): `[exchange-places] (items) 0 inconsistency(ies) in the composite ranking; hinge attribute drawdown flips 6 pair(s); 10/10 pairs fragile`

## Uses and limits

- Use it on a league table before acting on its order. Fragile pairs are the ones not worth arguing over, and the hinge is the column to measure best.
- In given-score mode the directions are inferred from correlation with the score, so a ranking that is wrong about a direction looks consistent.
- Exchanges are one attribute at a time. Two-attribute interactions are not tested. Paper-only for strategy rankings.
