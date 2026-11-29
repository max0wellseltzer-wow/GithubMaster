---
name: cascade
description: Propagate a threshold chain reaction through a network - a node flips once a large enough fraction of its neighbors already have - and report how far it spreads. Use this whenever Max models contagion with resistance - failure propagation through dependencies, adoption/influence cascades, a bank-run or blackout spreading, or asks "if these fail/adopt, how far does it spread?". Pairs with union-find (percolate) and keystone-find.
---

# cascade

Rumors, blackouts, bank runs, and viral adoption don't spread by mere contact - they spread by a THRESHOLD: you flip once enough of your neighbors already have. That threshold is why some seeds fizzle while others sweep the whole network, and why a system looks stable right up until one more failure tips a hub past its limit and the whole thing goes. This runs that dynamic to completion.

## The tool (ships with this skill)

`cascade.py` - pure stdlib, deterministic, selftest 6/6:

```
from cascade import propagate
propagate(graph, seeds, threshold=0.5)
# graph = {node: set(neighbors)}; -> {activated, size, fraction, swept}
python cascade.py --selftest
```

- A node activates when the FRACTION of its neighbors that are active reaches `threshold`; it iterates to a fixpoint. A low threshold spreads easily; a high one resists; enough seeds can tip a resistant hub.

## cascade vs connectivity (union-find)

Both spread through a network but ask different questions. `cascade` is CONTAGION WITH RESISTANCE - each node has a threshold, so the same graph can either fizzle or sweep depending on seeds and thresholds (model failure propagation, influence, adoption). `union-find`'s `percolate` is pure CONNECTIVITY - when do scattered pieces first link into one component as edges are added, with no threshold. Use `keystone-find` to then identify which node the network's integrity most depends on.
