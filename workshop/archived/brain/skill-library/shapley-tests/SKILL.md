---
name: shapley-tests
description: Game-theory credit for a test suite - from a mutant-by-test kill matrix (given, or built by running every test against every mutant in a temp copy of the repo) compute each test's Shapley value of the coverage game (each killed mutant's credit split equally among the tests that kill it; values sum to the mutants killed), its unique kills (keystone tests whose removal lets mutants survive), dead-weight tests that kill nothing, a greedy smallest covering subset, and the surviving mutants. Use this whenever Max asks which tests actually earn their keep, which tests are redundant, which single test guards the most, before deleting or merging tests, or after mutation-audit or plant-ledger to see who did the killing. Pairs with mutation-audit, plant-ledger, blast-radius-mutation and minimal-genome.
---
# shapley-tests

## Pitch [IMAGINED]
Cooperative game theory asks how to split a coalition's winnings fairly among its players. A test suite is a
coalition whose winnings are the bugs it catches; a kill rate scores the team and never the players.

## Mechanism [REAL]
For the coverage game v(S) = number of mutants killed by at least one test in S, the Shapley value (Shapley 1953) has
the closed form phi(t) = sum over mutants m killed by t of 1/|killers(m)| - by symmetry each mutant's unit of value is
shared equally by its killers, and efficiency makes the values sum to v(all). The selftest checks the closed form
against a Monte Carlo average of marginal contributions over 20,000 random player orders. The covering subset is the
greedy set cover (within ln(n) of the optimum).

## Procedure
1. Get a matrix: from your mutation runs (`{"mutant": ["test", ...]}`, [] for a survivor), or build it:
   `--build spec.json --root REPO` (tests as separate commands, mutants as {file, old, new}; temp copy only; every
   test must pass on the unmutated copy).
2. Read the ranking: high Shapley + unique kills = keystone; zero = dead weight in this mutant set (it may still
   guard something the mutants do not cover - say so before deleting it).
3. The covering subset is a fast smoke suite candidate, not a replacement for the suite.

## Usage
```
python shapley_tests.py matrix.json
test                                      shapley  unique  unique kills
a                                           1.833       1  m1
python shapley_tests.py --build spec.json --root REPO
python shapley_tests.py --selftest          # 10 PASS lines
```
Exit: 0 printed, 2 bad input or a red baseline.

## Evidence
Selftest: closed form equals 1 + 1/2 + 1/3 for a test sharing three mutants with 0, 1 and 2 others; Monte Carlo agrees
within 0.03; a two-test temp project builds the expected matrix and leaves the target untouched. The first selftest
used 4,000 Monte Carlo rounds and failed on sampling noise (0.065 off) - raised to 20,000 rounds with a 0.03
tolerance. Planted 3, caught 2 on the first round (a cover that grabs the alphabetically first test survived on tie-heavy data); a lopsided cover case was added and the rerun caught 3 of 3 (credit not shared, cover order, copy not restored).


## Provenance
skill-foundry dry run 2026-10-16: "shapley-tests: PASSES ALL GATES" (finder top hit minimal-genome norm 0.40;
metaphor BUILD - minimal-genome is a set cover over skills and needs, it has no per-test credit or kill matrix).

Pairs with mutation-audit, plant-ledger, blast-radius-mutation (how bad each survivor is), minimal-genome (set cover
for skills), plant-the-bug.
