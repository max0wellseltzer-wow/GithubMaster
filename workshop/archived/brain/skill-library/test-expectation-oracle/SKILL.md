---
name: test-expectation-oracle
description: Before a test's expected value is written down, derive it independently - a hand line in a comment or a tiny formula that shares no code with the thing tested - and check the fixture world for calendar gaps and kill-line edges; plus a scanner that lists expected values nobody derived (non-round floats and counts >= 10 with no hand line) and asserts that compare a call-free expression with itself. Use this whenever writing an assert with a number in it, when a new test is red and the code might be right ("code right, test wrong"), when a fixture has a calendar, a threshold or a kill line, and before calling a red test a bug.
---
# test-expectation-oracle

## The problem
"Code right, test wrong": 10 entries in 4 projects (mined 2026-10-16, layer 4, candidate #56), each 10-30 minutes:
- tv-forge E3: test_genome expected a 1.5-sigma target to be hit at +1.5 %, but rule_v2 measures LOG moves.
  E5: expected every fill delay to be one bar; the fixture world has a six-day calendar. E7: the stress case sat
  exactly on the kill line (0.5 exposure x 30 % gap = 15 %). E9: counted two bars after the start as bar 4; it is
  bar 3. E11: the selftest expected 80 RESOLVED; one window spans the fixture's calendar gap. Also E12, E14.
- tv-desk E3: a one-bar 6x spike is TWO breaks, not one. tv-blend E6. tv-core E11: the mutation tool's own first
  test expected the wrong survivor; the tool was right.
All were caught before shipping, so the cost is time, not money - but each one first looked like a code bug.
metamorphic-test covers functions with no oracle at all; plant-the-bug's BASELINE_RED section covers a test that
is red before anything is planted. This skill is the step before both: where the expected number comes from.

## Procedure
1. Before typing the expected value, write the hand line above it: `# 81 windows, minus the one across the gap = 80`.
   Use the definition the CODE uses (log vs simple return, bar open vs close, inclusive vs exclusive count).
2. Or compute it from an independent formula in the test (`math.log(1.015)`), never by calling the function
   under test (that oracle shares its bugs).
3. Look at the fixture world for the three edges that broke expectations: calendar gaps (weekends, a six-day
   week, 25-day months - time-semantics-contract's TC-MONTH), values exactly ON a threshold or kill line (move
   them off it, or test both sides), and windows at the first/last bar.
4. If the new test is red: suspect the expectation first (re-derive it by hand), then the code.
5. Run `expect_audit.py` on the test files you just wrote; give every X-MAGIC its hand line.

## The tool
```
python expect_audit.py tv-forge/tests/test_book_ruin.py     # X-MAGIC / X-TAUTOLOGY, test files only
python expect_audit.py --selftest                           # 9 PASS lines, SELFTEST PASS
```

## First real run (2026-10-16, read-only)
X-MAGIC counts per project's tests: tv-screener 47, tv-forge 12, tv-blend 9, tv-core 7, tv-desk 2 - existing
tests, mostly correct numbers without their hand line (for example tv-forge test_holdouts.py expects 700 and 600
with no derivation). Use it on NEW tests, not as a backlog. X-TAUTOLOGY: 0. The first draft flagged
`ruin_probability(..., seed=7) == ruin_probability(..., seed=7)` and `open_questions(base) == open_questions(base)`:
those are determinism tests (they can fail), so identical CALLS are no longer tautologies; only call-free ones are.

## Proof the selftest can fail
Planted 6, caught 6 (a hand line anywhere in the file accepted; counts never magic; approx() arguments not read;
determinism tests flagged; round floats like 0.25 treated as magic; non-test files read).

Pairs with plant-the-bug (BASELINE_RED), metamorphic-test, time-semantics-contract (fixture calendars),
numbers-pass and vacuous-success-audit (tests with no assert).
