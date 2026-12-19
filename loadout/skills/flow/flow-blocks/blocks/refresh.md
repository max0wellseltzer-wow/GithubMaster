---
name: refresh
kind: do
does: Bring each STALE and ONE MORE PASS branch up to date in its own worktree, keeping both sides' value; close superseded duplicates.
in: goal, census.md
out: refresh.md
cost: 4
---
Goal: {goal}. Work the branches named in {dir}/census.md as STALE or ONE MORE PASS, not LIVE ones.

Follow the `stale-branch-update` skill for each: a worktree per branch, merge the base in, resolve by kind,
commit (the gate runs), the repo's full check, push as a fast-forward. Check the branch tip again right before
the push; if its own session moved it, leave it. For duplicates, follow `duplicate-pr-sweep`.

Write {dir}/refresh.md: per branch, the pushed sha or why not, what was kept, what was dropped and why, the
check's result.
