---
name: plant-bugs
kind: decide
does: Plant small bugs in a copy, one at a time, and see which the tests never notice.
out: SURVIVORS.json
exits: missed, clean, refused
skill: flaky-test-verdict
run: works true_tests measure
cost: 0
---
The runner does this one. The suite must be green three times running first. Exit clean: every planted bug was caught, and there is
nothing to do. Exit missed: {dir}/SURVIVORS.json names each bug the tests slept through. The code under test is then locked.
