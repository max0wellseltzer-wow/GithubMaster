---
name: retest-bugs
kind: decide
does: Plant the same bugs again: enough are caught now, and no new test is flaky or brittle.
in: SURVIVORS.json
exits: pass, fail
run: works true_tests retest
cost: 0
---
The runner does this one. Exit pass: at least `floor` of the survivors are caught, the suite is steady, nothing brittle.
