---
name: pair-grid-report
description: Lists every conflicting pair of GithubMaster pieces from STACKS.md. Use when asked 'which pieces clash', before putting two pieces in one preset, or to see the pair grid without running it. Reads only.
---

# Pair grid (report)

The grid tells, for every pair of pieces, whether one installed on top of the other works. A cross marks a
conflict, and the word says what kind. This mode only reads the last full run's grid.

## Cost

Reads `workshop/bench/STACKS.md`. No model, no install, nothing rewritten.

## Steps

1. Read the grid's section, which starts at `## Every pair`:
   ```bash
   grep -n "## Every pair" {{GHM}}/workshop/bench/STACKS.md
   ```
2. List the conflict cells: any cell with one of the words `needs-`, `duplicate-guard`, `needs-empty`, `drops`,
   `overwrites`, `not-idempotent`, `breaks-check` or `error`:
   ```bash
   grep -n -E "needs-|duplicate-guard|needs-empty|drops|overwrites|not-idempotent|breaks-check|error" {{GHM}}/workshop/bench/STACKS.md | head -60
   ```
3. Read the cell's row and column names: the row piece was installed first, the column piece on top.
4. Note the grid's date: the grid is only as new as the last full run. Say so if it is old.
5. For a fresh grid, use `pair-grid-run`.

## Report

```
GRID:     from STACKS.md (last full run <date>)
CONFLICTS: <row> then <column>: <kind>; ... (or none)
NOTE:     <stale grid | none>
```

## Rules

- A missing cell is not a clean cell. Only the words above are conflicts.
- Read only: do not edit STACKS.md.

## When

Read the pair grid of GithubMaster's pieces from the generated STACKS.md and list every pair that conflicts, with the kind of conflict. Use when asked which pieces clash, before putting two pieces in one preset, or to see the grid without running it. Reads only.
