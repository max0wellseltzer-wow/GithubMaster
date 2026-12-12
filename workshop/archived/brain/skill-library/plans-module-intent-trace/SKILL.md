---
name: plans-module-intent-trace
description: Follows a trading plan through tv-exec's plans module to the intents it can create and lists the limits each must clear. Use this whenever a new plan is added.
---

# plans-module-intent-trace

1. List plans, intents and limits with `grep -n -i -E "def |class |intent|limit|refuse|reject" tv-exec/exec/plans.py tv-exec/exec/controls.py`, which prints each definition from both files.
2. For one plan, list each intent it can create.
3. For each intent, list the limit and control that can refuse it.
4. Print the table; blank cells are unchecked paths.

Parents: lock-preflight (what an action will cause) x abort-modes (abort plan per phase) x TRIAGE-dependency-tree

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
