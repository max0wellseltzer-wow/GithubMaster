---
name: bud
description: Split a small, self-contained sub-tool off a larger one with an explicit seam - the bud declares exactly what it needs from the parent and what it offers, and is valid only if it is autonomous (every need is provided) and minimal (strictly smaller than the parent); it can later reattach, merging new capability back. Use this whenever Max wants to extract a module/CLI/function out of a bigger one, carve a focused tool from a monolith, define a clean interface between a child component and its parent, or asks to "pull X out as its own thing". A reproduction-family skill (budding); pairs with code-cage and horizontal-transfer.
---

# bud

A hydra grows a smaller, complete copy off its body that then detaches and lives on its own. Extracting a sub-tool from a big one should work the same way: the offshoot is minimal, it is self-contained, and its point of attachment to the parent is explicit. The failure mode this prevents is the "extraction" that secretly still reaches into the parent's internals - a bud that looks detached but isn't.

## The tool (ships with this skill)

`bud.py` - pure stdlib, deterministic, selftest 6/6:

```
from bud import bud_off, reattach
b = bud_off(parent_api, "scorer", needs={"load", "cache"}, offers={"score"})
# b.viable iff autonomous (needs provided) AND minimal (offers strictly < parent)
parent_api = reattach(parent_api, {"score", "newcap"})   # merge the bud's grown capability back
python bud.py --selftest
```

- **needs** is the seam - the only names the bud may consume from the parent. If it needs something the parent doesn't provide, it is not autonomous (and `missing` names the gap).
- **minimal** guards against calling a whole clone a "bud": a real offshoot offers strictly less than the parent.

## How to use it to extract cleanly

Before you carve a tool out, write down its `needs` and `offers` and run `bud_off` - if it isn't autonomous, you've found the hidden coupling to cut before extracting, not after. Keep the seam (`needs`) as small as you can; a bud with a narrow seam is one you can test, move, or replace without disturbing the parent. When the detached bud grows new capability, `reattach` is the deliberate merge point back into the parent's surface. Design the bud's internals with code-cage; if instead you're moving a capability into an *unrelated* host, that's horizontal-transfer.
