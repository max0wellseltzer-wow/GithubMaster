---
name: pair-grid-run
description: "Rebuilds the pair grid: installs every pair, runs every selftest and hostile check, rewrites STACKS.md. Use when the grid is stale after many piece changes, or before a catalogue release. Slow; no tokens; asks first."
---

# Pair grid (run)

Runs every pair of pieces, one on top of the other, then the named stacks, selftests, hostile input and worktree
checks. Writes the generated `workshop/bench/STACKS.md`. Exit 1 when a cell differs from the expected grid.

## Cost and side effect (say this, then ask)

- No model is used. It takes a long time: every pair is an install and a check. Not timed here.
- It rewrites `workshop/bench/STACKS.md`, a tracked generated file. In a worktree that is a change to commit: ask the user which folder to run it in.
- Ask: "Run the full pair grid now? It takes a long time and rewrites STACKS.md in <folder>." Wait for yes.

## Steps

1. Confirm the folder (the main repo or a worktree) and that its git status is clean for STACKS.md.
2. Run the full grid:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py
   ```
   It prints one line per named stack, then `selftests`, `hostile` and `worktree` counts.
3. Read the exit code. 0: every expected cell matched and every check passed. 1: a cell differs, a named stack fails, or a selftest fails. Name each line that is not `ok`.
4. Read the new grid with `pair-grid-report`.
5. Show the STACKS.md diff. Do not revert it.

## Report

```
GRID:     <n> pairs, <k> conflicts (see pair-grid-report)
STACKS:   <n> named, <ok> hold
CHECKS:   selftests <ok|n failed>, hostile <n> runs <k> findings, worktree <n> asked <k> findings
EXIT:     0 | 1 (<which line>)
```

## Rules

- Run it once per change round, not per edit: it is slow.
- A cell that changes is a finding to report, not a file to hand-fix.

## When

Build the full pair grid of GithubMaster's pieces, install every pair in a throwaway repo, run every piece's selftest and the hostile and worktree checks, and rewrite the generated STACKS.md. Use when the grid is stale after many piece changes, or before a release of the catalogue. Slow; no tokens; asks first.
