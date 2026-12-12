---
name: move-intent-versus-result
description: Compare what brain/_the-move/move-log.md says the move intended with the tree that exists now. Use this whenever Max asks if the move did what it set out to do.
---

# move-intent-versus-result

1. Read the goal wording: `grep -n -i -E 'goal|intend|should|so that|into|->' brain/_the-move/move-log.md`. Write one checkable sentence per goal before looking at the tree.
2. Check each against the tree, for example `find brain -maxdepth 4 -name max-buttons -type d` and `wc -l brain/_the-move/move-log.md`. Use ls or git ls-files for other goals.
3. Print MET, NOT MET or UNDECIDABLE per goal, followed by the exact command that gave the answer.

Parents: omniscient-narrator (who knows what after each step) x clean-slate (mask the solution, keep the requirement) x S5 pre-register expectation

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
