---
name: tolerance-edge
description: For any epsilon or threshold decision (abs(a-b) <= eps, score > 0.5, drift < tol, Pine-style gt/ge with an EPSILON), find where the code REALLY flips by scanning and bisecting to adjacent floats, compare that edge with the declared threshold in units of eps (ON-EDGE / SHIFTED / MULTI-FLIP window / NO-FLIP), say which side the declared value itself falls on, run the eps/2 test (the decision must differ at declared minus and plus eps/2), measure a live input's margin in eps (NEAR-TIE under 1 eps), and emit a pytest test pinning the edge. Use this whenever Max or a test relies on a threshold or tolerance, when a near-tie input decides a signal, when < vs <= or an extra safety epsilon might have crept in, or before writing a boundary test. Pairs with escape-velocity, titration, test-expectation-oracle and probe-kit.
---
# tolerance-edge

## The problem (2026-10-12/13, re-found 2026-10-16)
The Active RSI review needed hand probes (styleC/probe_a2b.py, near_tie_series) to learn where an epsilon compare
actually flipped; the probe vanished with the scratchpad. A threshold has a declared edge (the spec's number) and a
real edge (where the code flips), and they drift: an extra epsilon "for safety", `<` vs `<=`, rounding before the
compare, a tolerance applied twice. escape-velocity measures how far one live input is from flipping in sd units;
titration finds a crossing of a monotone response. Neither checks the real edge against the declared one or writes
the boundary test.

## Procedure
1. Wrap the decision as a one-argument function of the input that moves (a lambda over the other arguments).
2. `python tolerance_edge.py mod.py:func --declared D --eps E [--span S]`. The tool scans +-span for every flip (more
   than one = MULTI-FLIP, a window not an edge - stop and say so), checks +-4 eps around D for flips narrower than
   the grid, bisects the flip to adjacent floats, and runs the eps/2 test.
3. Read the verdict: ON-EDGE (real edge within eps/2 of D and the eps/2 test passes) or SHIFTED by N eps. A SHIFTED
   edge is either a bug or a deliberate semantic (Pine's gt) - write which in the test's comment.
4. `--x VALUE` gives a live input's margin in eps; NEAR-TIE (< 1 eps) means a data revision can flip the call.
5. `--emit` prints a pytest test that asserts the observed answers at D -+ eps/2; review it, then keep it.

## Usage
```
python tolerance_edge.py mod.py:gt30 --declared 30 --eps 1e-10 --span 1 [--x 30.00000000005] [--emit]
declared 30.0  eps 1e-10  span +-1.0  -> SHIFTED
eps/2 test: decide(declared-eps/2)=False  decide(declared+eps/2)=False  FAIL (no flip inside +-eps/2)
real edge 30.000000000100002  offset +1.00002e-10 = +1 eps;  the declared value itself gets the lo-side answer
python tolerance_edge.py --selftest          # 11 PASS lines
```
Exit: 0 ON-EDGE, 1 SHIFTED / MULTI-FLIP / NO-FLIP, 2 bad input.

## Evidence
Real run 2026-10-16 on tv-screener's `prims.gt(x, 30.0)` and `prims.ge(x, 30.0)` (EPSILON 1e-10, read-only wrapper in
_evidence/gt_wrap.py): gt really flips at 30 + 1 eps and ge at 30 - 1 eps - both SHIFTED by exactly one epsilon, by
design (Pine semantics). A boundary test written for plain `>` at 30 + eps/2 would assert the wrong answer.
Selftest: planted 3, caught 2 on the first round (dropping the near-declared check survived because the selftest's
window sat on a grid point); an off-grid window check was added and the rerun caught 3 of 3.

## Provenance
skill-foundry dry run 2026-10-16: "tolerance-edge: PASSES ALL GATES" (finder top hit live-only-edge norm 0.21).
Source: deepmine C direction 2 (near_tie_series, probe_a2b.py).

Pairs with escape-velocity (margin of a multi-input rule in sd), titration (crossing of a monotone response),
test-expectation-oracle (derive the expected value independently), probe-kit (edge inputs), precision-domain.
