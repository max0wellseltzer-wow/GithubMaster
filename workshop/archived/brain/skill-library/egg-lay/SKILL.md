---
name: egg-lay
description: Lay a dormant offspring that hatches only when its conditions are met - freeze the spec of a thing NOW (its genome, hashed so tampering shows), attach an explicit hatch condition, and build it LATER when the environment is ready. Use this whenever Max wants to defer work until a trigger (free memory, a dependency landing, market hours, a date), capture an idea's full spec before building it, queue conditional future work, or asks to "park this until X" / "do this once Y is true". Pairs with pre-register and memory-gate.
---

# egg-lay

Some offspring should not hatch the moment they are conceived - they wait for the right environment. Egg-laying captures that: you deposit a self-contained, frozen spec now and it stays dormant until a named condition is true. This turns "I'll get to it when the box frees / when that lands / next week" from a vague intention into a committed egg with a hatch trigger you can actually check.

## The tool (ships with this skill)

`egg_lay.py` - pure stdlib, deterministic, selftest 5/5:

```
from egg_lay import lay_egg, is_hatchable
egg = lay_egg("longhold_runner", spec_text, hatch_key="free_mb", hatch_op=">=", hatch_value=1000)
if is_hatchable(egg, {"free_mb": current_free_mb}):  # ... build/run it now
python egg_lay.py --selftest
```

- **lay_egg** freezes the spec and stores its sha256 (the genome) with the hatch condition (a context key, an operator in `>= > <= < == exists`, and a value).
- **is_hatchable(egg, context)** returns True only when the condition is met - and refuses to hatch if the spec was altered after laying (a tampered genome) or the condition key is missing. Dormancy is the safe default.

## Why freeze-then-hatch, not just a TODO

A TODO is a vague note; an egg is a committed spec plus a checkable trigger. Freezing the spec first is the **pre-register** discipline (the hypothesis/plan exists, hashed, before the environment arrives, so it cannot be quietly rewritten to match what you later feel like doing). The hatch condition is what a scheduler or a watcher evaluates: for a memory trigger it is literally **memory-gate**'s job (hatch when `free_mb >= N`); for a dependency it is "does parent skill X exist yet". Lay the egg, then let the trigger - not your mood - decide when it hatches.
