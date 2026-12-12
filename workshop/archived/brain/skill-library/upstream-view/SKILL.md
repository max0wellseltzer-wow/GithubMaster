---
name: upstream-view
description: Trace what feeds one function or plan step back to depth N (callees, arguments, literals, builtins or earlier steps that share its nouns). Use this whenever Max asks where a number or step gets its inputs from before trusting it. Pairs with downstream-view, topo-sort and call-time-collaborators.
---

# upstream-view

A **vantage** lens: it stands at one node and looks only upstream. For Python code it walks the call graph backwards from the target, level by level (L0, L1, L2 ...). At each level it names the parameters and defaults, the literals and the outside calls (open, .read, print ...) that feed it. For a plan it walks back through earlier steps that share the target's nouns, and "the result" counts as the step before. The summary names the source nodes and the outside inputs.

## The tool (ships with this skill)

```
python upstream_view.py <file.py|plan> [--opt target=NAME|STEP_NO] [--opt depth=3] [--json]
python upstream_view.py --selftest
```

```python
from upstream_view import apply
v = apply(open("module.py").read(), kind="code", target="main", depth=2)
```

Example finding: `L1 score() <- params ['rows', 'k=42'] literals ['3.7', '42'] outside calls []`

## Uses and limits

- With no target given, it picks the node with the deepest upstream.
- Only calls by bare name inside one module are followed. Method calls, imports and dynamic dispatch show up only as outside calls.
- Plan links come from shared words, so two steps that depend on each other through an unnamed artifact look unlinked. view-from-the-end reports exactly those gaps.
