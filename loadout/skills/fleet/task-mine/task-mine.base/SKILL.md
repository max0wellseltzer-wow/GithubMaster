---
name: task-mine
description: Mines the repo's signals into N bounded tasks, each with evidence and a proving command. Use when the owner asks for 'N tasks', 'deep work', 'fix everything' or 'at least 100 things'.
---

# Task mine: N tasks the repo itself asks for

Mine, do not invent. Every task names the line or command output that asks for it.

## Sources, cheapest first

1. The repo's open lists: proof logs' "Open" sections, `ASKED.md`-style ask lists marked not answered.
2. The newest handoffs' "Left:" lines, and failure notes with no "Fixed" status.
3. The repo's own checks: run its checkup and full verify; every WARN or FAIL is a task.
4. A linter pass, real findings only: `python -m pyflakes` (undefined names, shadowed defs, duplicate imports, unused
   names). A shadowed `def selftest` is a real bug: the first one never runs (found 2026-12-15 in rtk_guard.py).
5. Every piece's selftest at low parallelism, with a timeout: anything red or slower than ~5 s.
6. Surface gaps: commands with no recorded output case, docs naming files that are gone.

## Leave out

Work open PRs already cover (read their titles), runs that cost money or wait on a plan window, renames or
decisions only the owner can make, and anything that would need invented evidence (eval cases nobody ran).

## Write one file

`/tmp/tasksN.md`, numbered, one line each:
`title | evidence (file:line or command output) | done looks like | proving command | size S/M | files`

Group so each group's files do not overlap another's (one worker per group, merges stay clean). Mark files you
did not open `(locate)`.

## Expect some premises to be stale

In the 2026-12-15 run, 3 of 44 tasks were already done or false when a worker looked. That is fine: the worker
checks first (`premise-check`) and reports a skip with evidence. Count skips in the total honestly.

## When

Turn a repo's own signals (open items in proof logs, handoff leftovers, memory and failure notes, checkup warnings, linter output, TODOs) into N concrete, bounded tasks, each with evidence, a done line and a proving command, grouped so tasks in one group share files and groups do not. Use when the owner asks for "N tasks", "deep work", "fix everything" or "at least 100 things", before fanning work out.
