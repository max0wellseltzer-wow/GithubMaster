---
name: symbiosis
description: Before coupling two components, measure who actually benefits and classify the relationship - mutualism (both gain), commensalism (one gains, one unaffected), parasitism (one gains, one harmed), or competition (both worse) - so you only build couplings that are genuinely worth it. Use this whenever Max wants to combine, integrate, or make two systems/signals/services depend on each other, asks "is it worth coupling X and Y?", or suspects one component is dragging another down. A reproduction-family skill (symbiosis); pairs with signal-fusion (hybrid vigor) and cross-breed.
---

# symbiosis

"It works when we wire them together" is not a good enough reason to couple two components - a parasite also "works", for the parasite. The honest question is who is better off. A lichen (mutualism, both partners gain) is worth building and keeping; a parasitic coupling (one gains while the other is dragged down) usually is not, and you want to SEE that rather than ship it. This measures each partner alone versus coupled and names the relationship.

## The tool (ships with this skill)

`symbiosis.py` - pure stdlib, deterministic, selftest 6/6:

```
from symbiosis import classify, measure
classify(a_alone, b_alone, a_coupled, b_coupled)   # -> {relationship, benefit_a, benefit_b, worth_coupling}
measure(a_fn, b_fn, couple_fn, score, x)           # runs the four measurements for you, then classifies
python symbiosis.py --selftest
```

- **mutualism** (both gain) and **commensalism** (one gains, none harmed) are marked `worth_coupling`.
- **parasitism** (one gains, one harmed) and **competition** (both worse) are not - the coupling is costing you.

## Why name the relationship, not just "better/worse"

A single combined score hides who is paying. A pair can show a net improvement while quietly degrading one partner (parasitism) - fine until that partner is load-bearing elsewhere. Classifying by per-partner benefit makes the trade visible, so you keep mutualisms, tolerate commensalisms, and refuse parasitisms. When the question is specifically "does the FUSED output beat both parents" (two signals into one stream), use signal-fusion's hybrid-vigor test; symbiosis is the broader relationship question about two things that keep their own identities.
