---
name: lemma-check-by-script
description: Test each stated lemma on random instances by script before relying on it. Use this whenever a proof uses a lemma whose proof is not given.
---

# lemma-check-by-script

1. Extract the lemma as a predicate with explicit quantifiers.
2. Generate at least 1000 random instances including edge cases.
3. Check the predicate and record failures.
4. Report the failure rate and smallest failing instance, or the extent of the clean run.

Parents: metamorphic-test (relations without an oracle) x cryptographer (reduction steps checked by game) x S4 cheap decider

Status: Method only: not yet tested on this project.
