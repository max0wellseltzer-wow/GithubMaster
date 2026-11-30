---
name: graft
description: Join a new, unproven capability (a scion) onto a proven base's guards (a rootstock) so the new thing inherits the base's input/output invariants and cannot violate them - a bad scion output is caught at the graft union. Use this whenever Max adds a new function/strategy/handler onto established infrastructure, wants a new idea to inherit existing validation/logging/safety, wraps unproven code in a trusted harness, or asks to "build X on top of our existing Y safely". A reproduction-family skill (grafting); pairs with code-cage and research-spine.
---

# graft

A gardener grafts a scion (the shoot that bears the new fruit) onto a rootstock (hardy, established roots); the plant keeps the roots' robustness while bearing the new fruit. Code grafting is the same move: take a new, not-yet-trusted capability and run it inside a proven harness's guards, so the new thing physically cannot violate the invariants the base already enforces. The value is that the scion does not get to be trusted on its own - the rootstock keeps it honest.

## The tool (ships with this skill)

`graft.py` - pure stdlib, deterministic, selftest 5/5:

```
from graft import graft
safe = graft(new_fn, rootstock_pre=validate_input, rootstock_post=validate_output)
safe(x)   # rootstock checks input -> scion runs -> rootstock checks the scion's output
python graft.py --selftest
```

- **rootstock_pre(x)** gates the input (the scion never runs on bad input).
- **rootstock_post(y)** gates the scion's output - this is what catches a *buggy scion*, since a new capability is exactly the thing most likely to emit a bad value.
- **on_reject** optionally returns a sentinel instead of raising.

## Why graft instead of just calling the new function

A new function called directly is trusted by default - its first bad output reaches whatever is downstream. Grafted, it is trusted by *the rootstock*, which already knows what a valid input and output look like for this pipeline. This is how to add a new signal onto the research-spine (it inherits ground-truth and forward-scoring), or a new handler onto a validated service, without re-earning the base's guarantees. Pair with code-cage when designing the scion itself.
