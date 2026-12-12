---
name: regen
description: Regrow a complete state from a partial fragment by applying derivation rules until nothing more can be derived - and report exactly which parts stay unreachable because the fragment lacked a stem. Use this whenever Max has partial data/config/state and wants to reconstruct the rest from rules, derive everything downstream of a few known seed values, compute a dependency closure, rebuild a cache or a full record from a minimal seed, or asks "what can I recompute from just these?". A reproduction-family skill (regeneration); pairs with egg-lay and research-spine.
---

# regen

A starfish regrows its whole body from one arm because the fragment carries enough to derive the rest. State can work the same way: given some known parts and a set of rules (each part derivable from parts already known), grow the fragment to a fixpoint - everything reachable gets rebuilt, and whatever can't be reached is named, so you learn precisely which stem part the fragment was missing.

## The tool (ships with this skill)

`regen.py` - pure stdlib, deterministic, selftest 6/6:

```
from regen import regenerate
rules = {"B": (["A"], lambda k: k["A"] + 1), "C": (["B"], lambda k: k["B"] + 1)}
r = regenerate({"A": 10}, rules)     # -> {whole, regrown, unreachable, complete}
python regen.py --selftest
```

- **rules**: `{part: (deps_list, derive_fn)}` where `derive_fn(known)` runs once all `deps` are known.
- It iterates to a fixpoint (so multi-step and diamond dependencies resolve in order), returns the regrown `whole`, the `regrown` parts, and any `unreachable` ones with `complete=False`.

## Why "unreachable" is the useful output

The honest answer to "can I rebuild everything from this fragment?" is often "no, and here's the one missing piece." `regen` gives you that instead of silently producing a partial state that looks whole. Use it to recompute derived state from a seed, to check whether a minimal saved fragment is enough to restore the rest (pair with egg-lay: an egg carries the stem a later regeneration needs), and to map the dependency closure of a research pipeline.
