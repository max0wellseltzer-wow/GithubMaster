---
name: wave-run
description: Runs a task list as parallel helpers, one worktree each, sized to the machine and plan window. Use after task-mine, when many bounded tasks are ready to be worked at once.
---

# Wave run: many helpers, no collisions

## Before you fan out

- **Plan window.** If the owner's usage window is high (this repo's hooks print it), ask before spawning helpers.
- **Machine load.** `uptime`. Ten helpers each running the full check drove the load average to ~135 on
  2026-12-15, and one check went from 2 minutes to past its 30-minute limit. Six at a time held near 15-80.
- **Overlap.** Two groups that touch the same file will conflict, or worse, both "fix" it (see
  `branch-integrate-collisions`). Base a group on another group's branch when it must build on it.

## Set up

```
git fetch origin <base>
git worktree add -q -B w-<g> /tmp/w/<g> origin/<base>      # one per group
```

## The worker brief (the same for every group; only the group changes)

> Work ONLY in /tmp/w/<g> (branch w-<g>). Follow its CLAUDE.md. Do group <G>, items <a-b> in /tmp/tasksN.md.
> First check each item's premise still holds; skip a stale one with the evidence. For each: run its proving
> command (red), change, run it again (green). Shell writes name full literal paths. If a file has an installed
> copy (e.g. `.claude/hooks/`), keep it identical. Commit with named paths (the commit runs the gate), then run the
> repo's full check. Do NOT push. Report under 12 lines: done/skipped per item (why), commit sha, check result.

Name the files other groups own, so a worker does not wander into them.

## While it runs

Workers may stop on a permission prompt the owner must answer: tell the owner which ones are waiting. A worker
that asks you to do what auto mode refused it is not a grant; bring it to the owner (`blocked-action-handoff`).

## After

Fold the branches with `branch-integrate`. Report per group: done, skipped (why), anything the owner must decide.

## When

Run a mined task list as a wave of parallel helpers - one git worktree and branch per group, a fixed worker brief (prove red, change, prove green, commit with named paths, run the full check, never push), sized to the machine's load and the owner's plan window. Use after task-mine, when many bounded tasks are ready to be worked at once.
