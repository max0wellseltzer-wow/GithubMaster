---
name: entanglement
description: Declare pairs of values that must stay correlated (equal, opposite, sum-to-a-constant, ordered) and check a state for any bond that has broken - a standing cross-field invariant checker. Use this whenever Max has fields that must always agree (debits+credits==0, start<=end, a split summing to 1, two mirrored settings), wants to catch when linked values drift out of sync, or asks to "make sure these always stay consistent". Pairs with conserve-check and doubt-mind.
---

# entanglement

Two entangled particles have states that stay perfectly correlated - know one, know the other - and a break in that correlation is decoherence. Lots of data has the same structure: debits and credits that must sum to zero, a start that must not exceed an end, split fractions that must total one, two settings that must mirror. This lets you DECLARE those bonds once and then check any state for the ones that have decohered - the always-true-together invariant that catches the bug where two fields quietly drift apart.

## The tool (ships with this skill)

`entanglement.py` - pure stdlib, deterministic, selftest 6/6:

```
from entanglement import entangle, check, EQUAL, OPPOSITE, sum_to, ordered
bonds = [entangle("debits", "credits", sum_to(0.0)), entangle("start", "end", ordered)]
check(bonds, state)   # -> {coherent, violations: [{bond, a, b, a_val, b_val}]}
python entanglement.py --selftest
```

- Built-in relations: `EQUAL`, `OPPOSITE`, `sum_to(total)`, `ordered` (a<=b); or pass any `(a, b) -> bool`.
- A missing value or a relation that raises counts as decoherence (it reports, never crashes).

## entanglement vs conserve-check

Related but different. `entanglement` checks a STANDING relation between two live values in one state ("these two must always agree"). `conserve-check` checks that a quantity is unchanged ACROSS a transformation (before vs after). Use `entanglement` for cross-field invariants you want to assert at any moment; use `conserve-check` to prove a refactor or migration preserved a total. Both turn an unspoken assumption into a loud failure.
