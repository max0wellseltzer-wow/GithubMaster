---
name: downstream-view
description: List every function or later plan step that consumes one target, transitively, with the blast radius as a share of the whole. Use this whenever Max is about to change a function or a step and wants to know what else breaks. Pairs with upstream-view, keystone-find and skill-graph.
---

# downstream-view

A **vantage** lens: it stands at one function or step and looks only downstream. It lists every caller or later step that consumes the target, transitively (D1, D2 ...). For each call site it says how the caller uses the returned value: kept, kept but never read (dead), passed into another call, returned onward, or discarded. The blast radius is the share of the other nodes that a change would reach.

## The tool (ships with this skill)

```
python downstream_view.py <file.py|plan> [--opt target=NAME|STEP_NO] [--json]
python downstream_view.py --selftest
```

```python
from downstream_view import apply
v = apply(open("module.py").read(), kind="code", target="load")
```

Example finding: `D1 main() consumes load() - line 11: kept as 'data' but never read (dead)`

## Uses and limits

- With no target given, it picks the node with the widest downstream.
- It covers one module and calls by bare name only. Callers in other files, imports and method calls are not seen, so the true blast radius can be larger.
- Plan consumption is inferred from shared nouns and "the result/the change" anaphora. It is a heuristic.
