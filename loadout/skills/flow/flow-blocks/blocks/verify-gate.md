---
name: verify-gate
kind: decide
does: Run the done-test and the repo's own gate; pass only on their words, never on an exit code alone.
in: FENCE.md
out: VERIFY.md
exits: pass, fail
cost: 1
---
Goal: {goal}. Round {round}. Last step: {last}.

1. The done-test from {dir}/FENCE.md (or the goal's line `done: <command>`).
2. The repo's gate: in GithubMaster `python -B workshop/bench/verifyGHM.py` (wants `VERIFY OK`); elsewhere the
   test command its README or CLAUDE.md names. Run it in the background if it is slow, and do other work meanwhile.
Exit **pass** when both say done in their own words. Exit **fail** otherwise: the first failing line, and whether
this work caused it (red on the base branch too? then it is not this work's, say so with the line, and pass).
Write {dir}/VERIFY.md: each command, its last lines, the verdict.
