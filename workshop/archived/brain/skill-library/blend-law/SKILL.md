---
name: blend-law
description: Declare an algebraic law over indicator or blend operators (scale equivariance, idempotence, bounds, composition) as a Python comparison, check it on seeded samples of floats, ints and random-walk series (lists and NaN warm-ups compared element-wise within a relative tolerance), refuse to count a PASS until a planted wrong law goes red on the same samples (else UNARMED), and map the knob values where the law flips between PASS and FALSIFIED by grid plus bisection. Use this whenever an operator law is added, relied on or cited, when Max asks where a property stops holding, before trusting an equivalence used for caching or canonicalising, and when an indicator is ported and must keep its invariances.
---
# blend-law

## The problem
The eager-cray plan (IC 7, IC 53, IC 60, O05; 2026-10-13) wanted operator laws that count only after a planted wrong
law turned the engine red, with PASS / FALSIFIED boundaries mapped along knob axes. The tv-blend engine never landed,
but the need did not go away: the desk indicators (`tv-desk/desk/indicators.py`) carry invariances nobody wrote down,
and a law checked with a loose tolerance passes everything.

## Procedure
1. Write the law as a comparison over the module's functions and named variables (`--var` specs).
2. Run `check`; read the arming line - "planted wrong law went red" is what makes the PASS count. UNARMED means
   the tolerance or the sample cannot see a 0.1% violation: tighten `--tol` or widen the variables.
3. On FALSIFIED read the counterexample (an exception inside the law is a counterexample too).
4. With `--knob`, read each BOUNDARY line and match it to the theory (e.g. RSI is scale-invariant only for c > 0).
Transporting laws through conjugated operators (the draft's step 4) is not built.

## Tool
```
python blend_law.py C:\Autotrade\tv-desk\desk\indicators.py --law "ema([c * v for v in xs], n) == [c * v for v in ema(xs, n)]" --var xs=series:60 --var n=int:1:30 --var c=float:0.1:10 --n 300
  PASS  ema([c * v for v in xs], n) == [c * v for v in ema(xs, n)]  (300 samples)
  planted wrong law went red: ema(...) == _nudge([c * v for v in ema(xs, n)])
python blend_law.py C:\Autotrade\tv-desk\desk\indicators.py --law "rsi([c * v for v in xs], n) == rsi(xs, n)" --var xs=series:60 --var n=int:2:20 --knob c=-2:2 --grid 9 --n 100
  BOUNDARY c: FALSIFIED up to 0, PASS from 4.65661e-10
python blend_law.py C:\Autotrade\tv-desk\desk\indicators.py --law "sma(xs, n) == ema(xs, n)" --var xs=series:40 --knob n=1:6:int --n 100
  BOUNDARY n: PASS up to 1, FALSIFIED from 2
python blend_law.py --selftest      # 10 PASS lines
```
Real runs 2026-10-16 (above). The module is imported from its path, so only point it at code you would import.
Exit 0 PASS armed or a boundary map, 1 FALSIFIED / UNARMED, 2 bad arguments.

## Proof
Selftest 10/10. Planted 7, caught 7 (`_work/p_law.json`: arming skipped, absolute tolerance, too-small nudge,
exceptions crash, integer bisection, float bisection, NaN equality).

## Provenance
skill-foundry dry run 2026-10-16: `blend-law: PASSES ALL GATES (dry run - nothing created)` (top finder hit
plant-the-bug norm 0.17). Source [REAL: C:\Autotrade\plans\tv_blend_v3_raw\skills\blend-law\SKILL.md].

Pairs with metamorphic-test (relations between runs), tolerance-edge (one threshold's exact edge), titration and
plant-the-bug.
