---
name: integrate
kind: do
does: Fold the wave's branches into the PR branch in an integration worktree, check collisions, run the full check, push.
in: goal, tasks.md
out: integrate.md
cost: 3
---
Goal: {goal}.

Follow `branch-integrate`, then `branch-integrate-collisions`: merge each group's branch in a fixed order in a
separate worktree, resolve conflicts by kind, run the selftest of every file two branches touched, run the
repo's full check once, fast-forward the PR branch and push. If the base moved, merge it in the same way.

Write {dir}/integrate.md: the merge order, each conflict and how it was resolved, each collision found, the
check's last line, the pushed sha.
