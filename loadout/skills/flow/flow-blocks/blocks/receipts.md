---
name: receipts
kind: carry
does: Publish results where future sessions will find them, linked from the file they read first.
in: goal, last
out:
cost: 1
---
Goal: {goal}. Last step: {last}.

Put the results (proofs, numbers, what was found, what is still open) in the repo's proof file, e.g. a PROOF.md,
newest first, each line with the command that showed it. Make sure the file a new session reads first
(CLAUDE.md or README) links to it. Results nobody finds are lost. The note you pass to `done`: the file and lines.
