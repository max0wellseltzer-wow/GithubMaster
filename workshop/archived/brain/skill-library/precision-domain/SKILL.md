---
name: precision-domain
description: Find the magnitude where float64 stops agreeing with exact integer math for an operation - call the function on random integers in each exponent band (2**k, 2**(k+1)] and on the same values as floats, compare the results exactly (NaN equals NaN), report per band how many differ with the first counterexample, the SAFE LIMIT (start of the first band that differs, stated as "no difference seen in N samples"), and emit the guard and its pytest test. Built-in ops (identity, sum, mean, prod2, diff2, cumsum) or any module function. Use this whenever code may receive huge integers (prices in tiny ticks, volumes, timestamps in ns, ids), when an int path and a float path of one calculation disagree, before adding an exactness gate, or when Max asks how big a value can get before the math goes wrong. Pairs with probe-kit, tolerance-edge, metamorphic-test and textbook-handshake.
---
# precision-domain

## The problem (2026-10-12/13)
The reference Active RSI gave different answers for Python ints and the same values as floats. A hand scan
(find252.py, styleP_probe_ints.py) found 276 of 3000 random series differ in (2**52, 2**53] and none below, so a gate
at 2**52 landed - the scanner did not (deep mine C 1.3 / direction 6). The next operation that meets big integers
(tiny-tick prices, ns timestamps, volumes) will be scanned by hand again.

## Procedure
1. Pick the function and the arity: `--func mod.py:f --n 8` (f gets a list of n numbers) or a built-in `--op`.
2. Scan the bands around 2**53: `--k 44:56 --samples 300`. Bands are signed by default.
3. Read the SAFE LIMIT: the first band with any difference. It is sampled evidence - write "no difference seen in N
   samples below 2**k", never "proved exact".
4. `--emit` prints the guard (raise above the limit) and a pytest test (the limit accepted, a found counterexample
   rejected). Put the guard where untrusted ints enter, not deep in the math.

## Usage
```
python precision_domain.py --func ar_wrap.py:ar --n 6 --k 48:54 --samples 150
   k  tried  differ  errors  first counterexample
  51    150       0       0
  52    150      15       0  [-6920386221799110, 8861838288153929, ...]
SAFE LIMIT 2**52: no difference seen in 600 samples below it
python precision_domain.py --op prod2 --n 2 --k 22:30          # SAFE LIMIT 2**26
python precision_domain.py --selftest          # 10 PASS lines
```

## Evidence
Real run 2026-10-16 on tv-screener's `custom.active_rsi` (read-only wrapper _evidence/ar_wrap.py, bytecode off):
bands 48-51 clean in 600 samples, band 52 differs in 15 of 150, band 53 in 80 of 150 - SAFE LIMIT 2**52, the same
limit find252.py found by hand on 10-13. Selftest: planted 3, caught 2 on the first round (requiring 2 differences
instead of 1 survived); a direct one-difference check was added, rerun caught 3 of 3.

## Provenance
skill-foundry dry run 2026-10-16: "precision-domain: PASSES ALL GATES" (finder top hit running-guard norm 0.16).
Source: deepmine C 1.3 and direction 6 (rescued d7d9593f/find252.py, styleP_probe_ints.py).

Pairs with probe-kit (huge-int edge probes), tolerance-edge (where an epsilon compare flips), metamorphic-test
(int vs float as a relation), textbook-handshake.
