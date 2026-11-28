---
name: equivalence-probe
description: Before writing a test to kill a planted bug, probe whether the plant can change behaviour at all - load the original and the planted copy of a file side by side (temp copies, the repo is never written), call the same function on seeded random and edge inputs, and print DIFFERS with a witness input (the seed of a killing test) or LIKELY_EQUIVALENT (stop and name the reason class). Reads plant files in tools/plant.py format (JSON lists of {"file","old","new"}) and flags MISSING and AMBIGUOUS cases. Use this whenever a plant survives, before writing a test for a new plant, when a card lists plants to be killed, when tests "cannot kill" a mutant, or before calling a mutant equivalent by hand. Companion to plant-the-bug and plant-ledger (it adds the witness search they lack).
---

# equivalence-probe

From session beadd1d3 (2026-10-19): five equivalent or false plants in one day, each found only after writing
tests that could not kill it - GT39 "The card's EMA-reorder plant is an equivalent mutant (IEEE commutativity)",
GT39 "The grid-mask plant is equivalent and was dropped", GT40 "'drop sort -> pairs fail' is false (pairs stay
joinable)", the tv-core anchor `code is not None` plant "equivalent ... retargeted to `if True or all(`", and
"prices high<low ... redundant because open is always present". tv-blend keeps tests/plants/EQUIVALENT.md for
the ones that got proved by hand. A differential fuzz answers the question in seconds, before a test is written.

## Procedure

1. `--list` the plant file: every case must be OK (one occurrence). MISSING means the code moved; AMBIGUOUS
   means tools/plant.py plants the FIRST occurrence, which may not be the one the card meant.
2. Probe each case on the function that contains it: `--func NAME --gen SPEC` (or `--gen-py`).
3. DIFFERS: copy the witness input into the killing test (it is the smallest-effort red test you will find).
4. LIKELY_EQUIVALENT: do not write a test. Name the reason class (IEEE reorder, redundant guard, normalised
   constant, unreachable branch, tie-break) in EQUIVALENT.md, or retarget the plant. If the tool says the plant
   is outside `--func`, probe the caller instead.
5. NO_VALID_CALLS: your generator is wrong (every call raised); fix it before believing anything.

## The tool

```
python equiv_probe.py --root REPO --plant tests/plants/x.json --list
python equiv_probe.py --root REPO --plant tests/plants/x.json --case N --func NAME --gen int:0:60
python equiv_probe.py --root REPO --file pkg/mod.py --old TEXT --new TEXT --func NAME --gen float:-5:5,list-float:-1:1:30
python equiv_probe.py ... --gen-py "dict(k=r.randint(1, 8), m=r.randint(1, 4), commutative=r.random() < .5, associative=True)"
python equiv_probe.py ... --rtol 1e-12        # float differences within rtol count as equal (default: exact)
python equiv_probe.py --selftest              # 15 checks
```

Pure stdlib (the target module may import numpy; results are normalised through `.tolist()`). Exceptions are
outputs: a plant that turns a ZeroDivisionError into 0 DIFFERS. Exact compare tells -0.0 from 0.0. Exit 0
DIFFERS, 1 LIKELY_EQUIVALENT, 2 MISSING / NO_VALID_CALLS / load error. Bytecode writing is off, so the repo gets
no new __pycache__ files.

Selftest (2026-10-19): `[equivalence-probe] selftest 15/15 PASS` - includes the (2k-3)!! bound plant
(equivalent), the IEEE commutative reorder (equivalent), a/b vs a*(1/b) (DIFFERS exact, equivalent at rtol
1e-12), a plant outside --func, exceptions vs values, all-raising inputs, and the source file left byte-identical.

Real-data receipt (2026-10-19, C:\Autotrade\tv-blend\tests\plants\p4_patterns.json, 24 cases all OK):
```
[20] double_factorial_odd  range(1, 2*k-2, 2) -> range(1, 2*k-1, 2)
LIKELY_EQUIVALENT after 2003 inputs, 1971 returned normally (plant inside func: True)
[0]  radical_inverse  (swap 'out += digit*scale' and 'scale /= base')
DIFFERS after 2 inputs; witness args=(1, 3)   original -> 0.3333333333333333   planted -> 0.1111111111111111
[22] count_blends  m ** (k - 1) -> m ** k   with --gen int:1:8,int:1:4
NO_VALID_CALLS: the original raised on all 2002 inputs (last: TypeError)
     ... with --gen-py dict(...commutative=..., associative=...)
DIFFERS after 1 inputs; witness args={'k': 6, 'm': 2, 'commutative': True, 'associative': True}  32 vs 64
```
The first matches EQUIVALENT.md's hand proof. The count_blends run first reported LIKELY_EQUIVALENT because both
versions raised TypeError on keyword-only arguments; that tool bug was fixed (NO_VALID_CALLS) and is now a selftest.
`git status` in tv-blend stayed clean.

## Uses and limits

- LIKELY, not proved: a random search can miss a narrow input region (a single magic value, a huge size). Edge
  values are tried first, but write the reason class down; widen `--gen` when in doubt.
- It calls one function. A plant in a class method needs `--func Class.method` only if the method is static or
  takes plain arguments; stateful objects need `--gen-py` building them, or a small wrapper module.
- Module-level side effects run twice (once per copy). Do not probe modules that write on import.
- Planted code that loops forever hangs the probe; there is no per-call timeout.
