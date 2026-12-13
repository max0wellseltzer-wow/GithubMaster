---
name: work
kind: do
does: Do the one move: the smallest change that does it, with a test that shows it.
in: goal, last
out:
cost: 3
---
Goal: {goal}. Round {round}. The move: {last}.

Make the smallest change that does this one move. Nothing else, even if tempting: write it down instead.
Add or run a test that fails without the change and passes with it. Run the repo's own tests for what you touched.
The note you pass to `done`: what changed (files, lines +/-) and the test command that showed it.
