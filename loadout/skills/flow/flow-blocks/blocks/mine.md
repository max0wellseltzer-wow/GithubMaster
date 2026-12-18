---
name: mine
kind: think
does: Mine the repo's own signals into N bounded tasks with evidence and proving commands, grouped by file.
in: goal
out: tasks.md
cost: 2
---
Goal: {goal}. N: the number in `n=` on the step line, or the goal's, or 40.

Follow the `task-mine` skill: open lists, handoff leftovers, failure notes, checkup and verify output, a linter
pass for real findings, slow or red selftests. Leave out what open PRs cover, paid runs, and the owner's calls.

Write {dir}/tasks.md: numbered, `title | evidence | done looks like | proving command | size | files`, in groups
whose files do not overlap.
