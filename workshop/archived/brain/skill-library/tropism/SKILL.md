---
name: tropism
description: Combine several competing directional drives - each a direction and a strength - into one net direction, where a dominant drive wins and balanced opposing drives cancel. Use this whenever Max wants to merge multiple weighted objectives/forces/preferences into a single heading or decision direction, blend competing pulls (speed vs safety, cost vs quality), or asks "given these competing priorities, which way do we go?". Pairs with gravity-cluster and quorum-sense.
---

# tropism

A plant shoot feels light pulling one way and gravity another, and grows in the direction that integrates them, weighted by each stimulus's strength. That is a clean primitive for multi-objective steering: when several forces or priorities pull in different directions with different strengths, the resultant is their weighted vector sum - a strong drive dominates, and equal opposing drives cancel into indecision (which is itself useful to detect).

## The tool (ships with this skill)

`tropism.py` - pure stdlib (vectors), deterministic, selftest 6/6:

```
from tropism import net_direction
net_direction([{"dir": (1, 0), "strength": 2.0}, {"dir": (0, -1), "strength": 1.0}])
# -> {direction: (unit vector), magnitude: how decisive, undecided: bool}
python tropism.py --selftest
```

- Each stimulus is a `dir` (vector) and a `strength` (weight); the result is the normalized net direction, the resultant magnitude (decisiveness), and `undecided` when the drives cancel.

## Uses

Blending competing objectives into one move (a robot steering between goal-seeking and obstacle-avoidance; a recommendation balancing relevance and freshness; a trade-off between speed, cost, and risk expressed as weighted directions). The `undecided` flag is a genuine signal - when strong opposing drives cancel, forcing a direction would be arbitrary, and you may want `symmetry-break` to pick deliberately or `quorum-sense` to require clearer agreement first. `tropism` combines DIRECTIONS; `gravity-cluster` groups POSITIONS by attraction.
