---
name: fix-cause
kind: do
does: Fix the cause the locked check shows, with the fewest lines that do it.
in: goal, last, LOCKED.json
skill: already-done, rebuild-detector-quick
cost: 3
---
Goal: {goal}. Round {round}. The gate said: {last}.

First `already-done`: is it fixed on the base branch already? Then `rebuild-detector-quick`: does the repo have the helper you
are about to write? Fix the cause, not the symptom, in the code and never in the check.
Every hunk you change from here on will be taken out alone (tests and earlier edits do not count): one whose absence no check notices is a passenger. Take passengers out, or give the
reason in {dir}/WAIVE.json as {"file:line": "why, in four words or more"}. The suite is also run with its test files as they were when the check was locked. Round 3 is the last: if the same thing failed twice, the cause is wrong.
