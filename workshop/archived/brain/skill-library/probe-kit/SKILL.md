---
name: probe-kit
description: "Probe a module's edges from one JSON spec instead of a throwaway script - empty input, one row, ties, NaN, huge ints, overflow, Windows paths, wrong lengths - print a table of what each edge returned (OK / FAIL / SEEN), record the observed answers as a golden regression fixture, and bisect one failing list input down to its smallest failing form (delta debugging, keeps two-element causes). Use this whenever you are about to write probe_*.py, edges.py or diag2.py, before trusting a new function at its edges, while chasing one failing case, or when someone says probe it, what does it do on empty, edge cases, shrink the failing input or why does this one case fail."
---
# probe-kit

## The problem
Layer 7 of the 2026-10-16 mining read the scratch scripts of five sessions: 12 hand-written probe scripts in 4
sessions (styleP_probe_cloud / edges / gen / ints, styleC/probe_a2 / a2b / a5, e4/probe_need, win_probe,
refetch_probe, rt_null_probe / sanity) and 6 numbered diag scripts in one (styleC/diag.py .. diag5.py). Every one is
the same loop - import, call with edge inputs, print - written in 15-30 minutes, and every one vanishes with its
scratchpad, so the edges it found are never re-checked. api-probe covers outside APIs only; this is for our code.

## Procedure
1. Write the spec (Write tool, not a heredoc - JSON with backslash paths breaks in heredocs): target
   `module.py:func` (relative to the spec) or `pkg.mod:func`, and one probe per edge. Leave `expect` out where you
   do not know the answer yet - the probe then shows what the code does (SEEN).
2. Run it and read the table. Decide each SEEN: is that the behaviour you want? Write the expectation, or fix the code.
3. `--record golden.json` freezes every SEEN into an expectation (raises / equals / is_nan); keep golden.json beside
   the module's tests as a regression fixture, or turn its rows into pytest cases.
4. One case fails on a big input? `--bisect NAME` shrinks the probe's first list argument to the smallest input
   that fails the same way, and that small input becomes a new probe and a test.
5. Pair the table with metamorphic-test for relations (scaling, order) when no single right answer exists.

## Usage
```
python probe.py spec.json                      # exit 0 OK/SEEN only, 1 a FAIL, 2 bad spec
probe          input                                  returned                                 verdict
empty          [[], []]                               None                                     SEEN
nan            [[1.0, nan, 3.0], [1.0, 2.0, 3.0]]     nan                                      SEEN
perfect        [[1, 2, 3], [2, 4, 6]]                 1.0                                      OK
probes: 7  OK: 2  FAIL: 0  SEEN: 5
python probe.py spec.json --record golden.json # then: python probe.py golden.json -> OK: 7
python probe.py spec.json --bisect mixed       # BISECT mixed: 16 -> 1 values in 6 calls: [-7]   (exit 1)
python probe.py --selftest                     # 12 PASS lines
```
Expectations: raises (exception class name), equals (NaN equals NaN), approx + tol, is_nan, is_none, finite, type,
len. JSON may hold NaN and Infinity.

## Evidence
Real run 2026-10-16 on a copy of rank-stats' `pearson`: 7 probes, OK 2, SEEN 5; recorded, then golden 7/7 OK. One
finding for that skill: a NaN in the input returns `nan`, not the None its description promises for undefined cases.
Planted 6, caught 3 on the first selftest (wrong exception type accepted, bisect without complements, NaN-equality
in lists all survived); the selftest gained three checks and the rerun caught 6 of 6.

Pairs with metamorphic-test (relations), plant-the-bug (prove the tests can fail), api-probe (outside APIs),
doubt-mind (the method for chasing one case), numbers-pass.
