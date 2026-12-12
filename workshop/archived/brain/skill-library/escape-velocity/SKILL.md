---
name: escape-velocity
description: Measure how close a rule's decision came to going the other way - the smallest change to its named numeric inputs, in standard deviations of each input's recent moves, that flips fire to no-fire (or back), per input by bisection and jointly by a minimum-norm direction search, with a FRAGILE / MARGINAL / SOLID / UNREACHABLE verdict. Use this whenever Max asks "how close was this signal to not firing?", "how sensitive is this alert/gate/screener rule to its inputs?", "would a tiny data revision have changed the call?", or wants a margin of safety on any threshold decision. Pairs with titration, signal-vetting, lag-audit and hysteresis.
---

# escape-velocity

Escape velocity, v_esc = sqrt(2GM/r) (from memory - verify), is the smallest kick that turns a bound orbit into an escape. It is a margin, not a trajectory: it tells you how far the body is from the boundary between two fates.

A signal rule has the same boundary. "RSI below 30 and volume ratio above 2" fired today - but did it fire by a mile or by a hair? If a one-bar data revision (TradingView revises recent bars), a slightly different close, or a different vendor would have flipped it, the decision is noise-thin. This tool rescales every input by its own recent volatility (sd of its one-step moves), then finds:

- per input: the smallest signed move, in sd, that flips the decision (outward geometric scan to bracket, then bisection);
- jointly: the minimum-norm flip in sd units (all axis and pairwise directions plus seeded random ones, then a coordinate refinement of the direction). For a linear rule w.x > c this reaches the analytic distance |w.x0 - c| / ||w * scale|| - the selftest checks it to 1%.

Verdict on the joint margin: FRAGILE < 0.5 sd, MARGINAL < 1 sd, SOLID >= 1 sd, UNREACHABLE if nothing flips within `max_sd` (default 10).

## The tool (ships with this skill)

`escape_velocity.py` - pure stdlib, selftest 8/8 (<1 s):

```
from escape_velocity import escape, threshold_rule, scales_from_history
rule = lambda v: v["rsi"] < 30 and v["vol_ratio"] > 2
scales = scales_from_history({"rsi": rsi_hist, "vol_ratio": vr_hist}, window=20)   # or give sds directly
r = escape(rule, {"rsi": 27.5, "vol_ratio": 2.4}, scales)
r["per_input"]["rsi"]   # {"sd": +0.625, "raw": +2.5, "flip_at": 30.0}
r["joint"]              # {"sd": ..., "move_sd": {...}, "move_raw": {...}}
r["verdict"]            # FRAGILE / MARGINAL / SOLID / UNREACHABLE
```

The rule is any Python callable taking a dict of inputs and returning truthy/falsy - a screener condition, a risk gate, an alert threshold, a deploy check.

## Uses and limits

- The search assumes the first boundary crossing along a ray is the one that matters; a rule with a flip region narrower than the scan step (15%) can be missed. Rules with discrete inputs (counts, categories) should be probed by hand.
- Joint search is exhaustive over pairs only up to 12 inputs; above that it relies on random directions plus refinement.
- The margin is only as meaningful as the scales. sd of one-step moves answers "one bar of ordinary noise"; use the sd of revisions or of cross-vendor differences to answer "would a data revision flip it?".
- A large margin says the call was stable, not that it was right. Trading use stays paper-only; pair with forward-score for whether the rule pays.
