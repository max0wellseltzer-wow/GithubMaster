---
name: vanishing-point
description: Finds the single dependency that every line of a plan converges on (the latest common ancestor of all end steps in the dependency graph) plus every bottleneck step. Use this whenever Max has a multi-step plan and asks what everything hinges on. Pairs with topo-sort, keystone-find, blast-radius-mutation and pov-core.
---

# vanishing-point

A FOCUS lens of the point-of-view family (engine: pov-core). In a perspective drawing, every line meets at one point. In a plan, that point is the latest step that every end step depends on: the last moment before the work fans out, where a slip delays everything after it. The lens builds the dependency graph and names that step. It also lists every bottleneck, meaning a step that every source-to-end path has to cross.

## The tool (ships with this skill)

```
python vanishing_point.py --selftest
python vanishing_point.py <plan|items.json> [--json]
```
```python
from vanishing_point import apply
apply([{"name": "a", "deps": []}, {"name": "b", "deps": ["a"]}, {"name": "d", "deps": "b, c"}, ...])["stats"]
# vanishing_point, bottlenecks, sinks, sources
```
Example: `[vanishing-point] (plan) converges on '5. land the change on main'; 1 source(s), 1 end(s), 5 bottleneck(s)`

## Uses and limits

- Items with explicit `deps`, `after`, `needs` or `depends_on` give an exact graph. Unknown dependencies and cycles are refused.
- A plain plan gets a heuristic graph: a step depends on every earlier step that shares a content-word stem with it, and otherwise on the step just before it. A plan with no shared words therefore reads as a straight chain.
- If the end steps share no common ancestor, the lens says there is no single point. It never invents one.
