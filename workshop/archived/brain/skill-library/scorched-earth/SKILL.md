---
name: scorched-earth
description: Assumes every item or function is gone and ranks the rebuild order by how many others each one unblocks, flagging dependency cycles. Use this whenever Max asks what to restore first after a wipe or which module everything leans on. Pairs with topo-sort, keystone-find, ouroboros and pov-core.
---

# scorched-earth

An OBLITERATE lens of the point-of-view family (engine: pov-core). Everything built is assumed gone. The lens rebuilds in a topological order that, among the nodes whose needs are met, always takes the one with the most transitive dependents next, so the first rebuilds unblock the most. Cycles have no rebuild order and are named; needs outside the inventory are listed as externals.

## The tool (ships with this skill)

```
python scorched_earth.py --selftest
python scorched_earth.py <items.json|module.py|plan.txt> [--json]
```
```python
from scorched_earth import apply
v = apply("C:/path/module.py"); v["stats"]["order"], v["stats"]["cycle"], v["stats"]["unblocks"]
```
Dependencies: items with `needs`, python code (a function needs the functions it calls by bare name), or a plan (shared word stems with an earlier step).

Example: `[scorched-earth] (code) after a wipe rebuild load first (unblocks 1 of 2); 0 in a cycle`

## Uses and limits

- Code mode sees only direct calls by bare name inside one file; methods, imports and dynamic calls are invisible.
- "Unblocks" counts dependents, not effort or value; a cheap leaf may still matter more to Max.
- Plan mode links steps only by shared word stems (heuristic).
