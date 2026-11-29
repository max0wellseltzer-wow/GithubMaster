---
name: maintainer-eye
description: Score each Python function from a future maintainer's seat (magic numbers, length, nesting, fan-in and fan-out, missing docstrings, bare excepts, hardcoded paths). Use this whenever Max asks whether code will still be understandable in six months. Pairs with outside-in, mutation-audit and code-cage.
---

# maintainer-eye

A **time and persona** lens that sits in the chair of whoever inherits this code in six months. It scores each function out of 100, printing every penalty and its weight:

- length over max_lines (-1 a line);
- nesting depth over 3 (-10 a level);
- magic numbers, excluding defaults and 0, 1, -1, 2, 100 (-5 each);
- no docstring (-10);
- bare except (-15);
- hardcoded paths (-10);
- one-letter names (-2 each);
- fan-out over 7 callees (-3 each).

Fan-in is shown alongside, and "fix first" is the lowest score weighted by how many callers depend on it.

## The tool (ships with this skill)

```
python maintainer_eye.py <module.py> [--opt max_lines=30] [--json]
python maintainer_eye.py --selftest
```

```python
from maintainer_eye import apply
v = apply(open("module.py").read(), kind="code")
```

Example finding: `score(): 83/100, fan-in 1 - magic numbers ['3.7']; no docstring; one-letter names ['r']`

## Uses and limits

- The weights are a house heuristic, not an industry standard. Compare scores within one codebase, not across codebases.
- It measures readability signals, not correctness.
- Fan-in counts calls by bare name inside the module only.
