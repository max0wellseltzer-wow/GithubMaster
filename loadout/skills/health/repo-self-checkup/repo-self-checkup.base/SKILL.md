---
name: repo-self-checkup
description: Runs GithubMaster's fast static self-checks and names each fault. Use before committing a GithubMaster change, when starting work there, or asked 'is GithubMaster itself sound'. Reads only.
---

# Repo self checkup

GithubMaster checks itself with small checks of its own. They read the repo as it stands and change nothing. They are
for GithubMaster only, not for a workspace (use workspace-health-check-report for that).

## Steps

1. Run the checkup from anywhere:
   ```bash
   python -B {{GHM}}/workshop/bench/checkupGHM.py
   ```
2. Read the last line. It gives the count of checks and faults. Exit 1 means a fault.
3. If there are faults, group them by the three groups the checkup names:
   - Parts: a single piece (compiles, loads, has a docstring, is stdlib only, is in place).
   - Whole: the pieces together (stacks, order, copies, map, proof, readme, guards, root).
   - Words: what the pages say about the pieces (paths, retired names, tables, generated files).
   Each fault line names its file. Keep it as written.
4. Report in this shape:
   ```
   CHECKUP: <checks> checks, <faults> faults
   Parts: <each fault, or none>
   Whole: <each fault, or none>
   Words: <each fault, or none>
   ```

## Rules

- Read only. This skill fixes nothing, even an obvious fault. The owner decides.
- A fault in a file the change did not touch is still a fault. Report it, and say it was there before.
- Run it again after a fix to confirm the count.

## When

Run GithubMaster's own fast static checks on its parts and its whole, about two seconds, and say each fault - compile, load, docstrings, stdlib only, stacks, copies, words and tables. Use before a GithubMaster change is committed, at the start of work in GithubMaster, or when someone asks "is GithubMaster itself sound". Reads only and fixes nothing.
