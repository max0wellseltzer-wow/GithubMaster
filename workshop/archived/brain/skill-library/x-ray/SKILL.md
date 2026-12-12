---
name: x-ray
description: Shows the hidden structure of a text as a claim tree, linking each claim to the claims that support it through because, so and therefore, and listing unsupported top claims. Use this whenever Max reads an argument and wants to see what rests on what. Pairs with steelman, evidence-only, falsifier-view and pov-core.
---

# x-ray

A FOCUS lens of the point-of-view family (engine: pov-core). It looks through the prose to the bones of the argument. Clauses become nodes and support connectors become edges: "A because B", "Because B, A", "A, so B", and a sentence that opens with So or Therefore is supported by the previous conclusion. A support clause joined by "and" splits into separate supports. The tree prints each conclusion with its supporters indented beneath it. The view reports depth, the bare claims that stand on nothing, and the share of claims that hold something up.

## The tool (ships with this skill)

```
python x_ray.py --selftest
python x_ray.py <file|text> [--json]
```
```python
from x_ray import apply
for f in apply("argument.md")["findings"]: print(f["what"])
```
Example:
```
CLAIM [s2] we pause the lane
  because [s1] the edge shrank
    because [s0] The fill rate fell
      because [s0] spreads widened
```

## Uses and limits

- Only explicit connectors make links. Implicit support between neighbouring sentences is invisible, so prose without connectors shows up as a row of bare claims.
- "Since" in its time sense ("since Monday") is read as a reason.
- It shows the structure and does not judge the supports. Pair with evidence-only or falsifier-view.
