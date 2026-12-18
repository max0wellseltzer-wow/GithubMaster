---
name: repro
kind: decide
does: Make the failure happen on purpose, with one command, before any fix.
in: goal, FENCE.md
out: REPRO.md
exits: seen, unseen
cost: 2
---
Goal: {goal}. Last step: {last}.

Follow the `prove-then-fix` skill's first step (and `diagnosing-bugs` when the cause is hidden).
1. The smallest command that shows the failure on today's code: a test, a selftest case, a hook fed one event
   on stdin, a replay line. Work on a throwaway copy when the failure writes or deletes.
2. Run it twice. Same failure both times: exit **seen**. Flaky: say how often, and make it steady first.
3. Cannot make it appear after three honest tries: exit **unseen**, with what was tried. A fix to a failure
   nobody can see is a guess, and this flow does not ship guesses.
Write {dir}/REPRO.md: the command, the output that shows the failure, what it should have said.
