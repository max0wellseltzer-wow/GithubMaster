---
name: null-calibration-certificate
description: Give a null/test method (any function series -> p-value) a stored certificate - its measured false-positive rate with Wilson intervals on a fixed, seeded set of no-edge markets (iid, fat-tailed t(3), AR(1), GARCH-style clustering, volatility regimes), keyed by the sha256 of its code - that goes STALE when the code changes, and a gate that refuses to accept a p-value unless the certificate is VALID. Use this whenever a p-value from a project null will be quoted, a gate or screen cites a null, a null method is written or edited, or Max asks "is this p-value honest?", "has this null been checked since the change?", "certify the null". Pairs with self-attacking-referee (which measures and chooses judges; this skill persists the measurement and enforces it), reproduce-before-rejudge and signal-nulls.
---
# null-calibration-certificate

Pairs with self-attacking-referee: that skill measures a judge's false-alarm rate in the moment; this one makes the
measurement a durable artifact tied to the exact code, and refuses p-values once the code has moved on.

## The problem (deep mine B 4.10, read 2026-10-16)
`e20.py` in scratch e4e41a0f measured the project's evaluate null rejecting **0.230** of no-edge runs against a
nominal 0.05. The measurement lived in a scratch script; nothing stopped the same null's p-values being quoted the
next day, and nothing would notice when later speed edits (`c6_edit.py`) changed the code the measurement was about.

## Procedure
1. Expose the method as `pvalue(series) -> float` in a .py file (H0: mean 0). If it imports helpers whose
   behaviour matters, list them with `--also` so they are hashed too.
2. `issue` the certificate (300 trials x 5 worlds at n=250 takes seconds for a fast method). Commit the JSON
   beside the method.
3. Any script that quotes a p-value calls `gate` first: ACCEPT only under VALID.
4. STALE -> re-issue (the code changed). FAILING -> the method calls luck an edge on a named world: fix it or
   choose another (self-attacking-referee's null tournament), never quote it.

## The tool (iid/ar1 lines are the selftest's naive-z run)
```
python nullcert.py issue method.py:pvalue cert.json --trials 300
certificate for method.py:pvalue  sha256 02ba17947d71  alpha 0.05  trials 300  n 250
  iid      FPR 0.060  Wilson95 [...]  PASS
  ar1      FPR 0.260  Wilson95 [...]  FAIL
VERDICT: FAIL
python nullcert.py check cert.json          VALID (0) / STALE (4) / FAILING (5)
python nullcert.py gate cert.json --p 0.012 ACCEPT p=0.012 (...) | REFUSE p=0.012: certificate STALE (...)
python nullcert.py --selftest
```
FAIL rule: a world's Wilson 95% lower bound above alpha. With 300 trials a method at 8% can still PASS; raise
`--trials` for a tighter certificate. Hash: file name + bytes with CRLF folded to LF (a line-ending change is not
a code change). `t_pvalue(t, df)` is exported for method files.

## Proof (selftest 11/11)
Naive z-test on AR(1) phi 0.5 no-edge data: FPR 0.260 -> FAIL; on iid: 0.060 -> PASS. Batch-means t (10 batches)
passes all five worlds (0.027-0.060). Gate accepts under VALID, refuses FAILING and STALE (one-line code edit);
CRLF-only rewrite stays VALID; t(9) critical value and Wilson interval match textbook values.
Planted 5, caught 5 (FAIL rule inverted, hash skips the method file, AR(1) world made iid, gate lets FAILING
through, CRLF not normalised).

## Limits
Five worlds are a floor, not proof: a method can be miscalibrated on a shape not in the set (cross-sectional
same-day clustering - use self-attacking-referee's null_audit_sweep for that). The hash covers only the files named.

## Provenance
- skill-foundry dry run 2026-10-16: `null-calibration-certificate: PASSES ALL GATES` (finder top hit self-attacking-referee norm 0.28 vs 0.6; metaphor BUILD; no collision).
- Concrete use: wrap a project null (e.g. a p_value function in tv-tests/harness/nullmodel.py) as file.py:pvalue, issue its certificate once, and have a gate script call nullcert.py gate before quoting any p-value from it - the evaluate null that ran at 0.230 FPR (deepmine B 4.10) would have been refused.
