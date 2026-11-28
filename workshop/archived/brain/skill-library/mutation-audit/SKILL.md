---
name: mutation-audit
description: Who tests the tests? Plant small bugs (flipped comparisons, swapped + - * /, nudged constants, and<->or) into a skill's tool IN MEMORY and rerun its own --selftest on each mutant; report the kill rate and every surviving mutant by line - the exact places a selftest is blind. The file on disk is never touched. Use this whenever Max asks whether a skill's (or any tool's) tests actually catch bugs, after writing a selftest, before trusting a "PASS", or to find which skills have the weakest tests. plant-the-bug applied to skill-health; pairs with weak-assert-scan and skill-health.
---

# mutation-audit

A selftest that passes proves little until you've seen it fail. This skill breaks the code one small change at a time and checks whether the test notices. Each surviving mutant falls into one of two cases: a real blind spot (a branch, formula or boundary the test never pins down), or an equivalent mutant that can't change behaviour. `plant-the-bug` has the rules for telling them apart.

## The tool (ships with this skill)

`mutation_audit.py` - pure stdlib, selftest 7/7:

```
python mutation_audit.py path/to/tool.py --sample 20 --timeout 60
python mutation_audit.py --skills kelly-sizing,fdr-control --sample 12
```

- Mutants are compiled under the tool's real path, so sibling-skill imports still resolve. Code inside `_selftest`/`main` and the `if __name__` entry point is never mutated, because flipping the entry point would fake a "survivor".
- First run (2026-10-15): fdr-control 67%, kelly-sizing 75%, ewma-vol 58%. The survivors included real gaps: kelly's selftest only uses even odds, so `/` and `*` give the same answer; Holm's false-positive control is never tested; ewma-vol's decay formula is never pinned.

## Uses and limits

Each mutant runs the full selftest, so cost is mutants × selftest time. Sample a few skills at a time rather than the whole library. A kill rate measures the selftest against these four mutation kinds only. Nudged constants in test-data helpers usually survive harmlessly.
