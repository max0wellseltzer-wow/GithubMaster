---
name: one-guard-many-profiles-find
description: "Finds the copies of the layout guard in a repo: same, older, and which profile each gets. Use when a repo has two layout guards, after a seed install, or before merging them. Reads only."
---

# One guard, many profiles (find)

The layout guard is one file, `loadout/guards/layout/guard.py`. It picks its layout by where it sits: a copy at
`.claude/guard.py` gets the seed profile, a copy at `.claude/hooks/session_guard.py` gets the project profile.
Copies drift apart when a fix reaches only one of them. This report finds the copies and says what each one is.

## Steps

1. List the candidate files in the repo:
   ```bash
   find <repo>/.claude -name '*guard*.py' -not -path '*/__pycache__/*'
   ```
2. Compare each one with the master file, by content:
   ```bash
   cmp -s {{GHM}}/loadout/guards/layout/guard.py <file> && echo "same as master" || echo "differs from master"
   ```
   Run it once per file from step 1.
3. Name each copy's profile by its place: `.claude/guard.py` is seed, `.claude/hooks/session_guard.py` is project.
   Any other place is not a known layout: say so.
4. Report in this shape:
   ```
   LAYOUT GUARD COPIES: <count> in <repo>
   <path>: <same as master | differs (older or edited)> profile <seed | project | unknown>
   faults: two copies of the layout guard | a copy that is not the master | none
   ```

## Rules

- Read only. Never delete or overwrite a copy from here; the replace version does that, after the owner's yes.
- A copy that differs may hold a fix the master lacks. Say so, and do not call it stale until the owner has checked.
- A repo with no `.claude/` folder has no layout guard. Say "none installed".

## When

Find the copies of the layout guard in a repo (a seed guard.py, a session_guard.py, any other copy of the same guard) and say which are the same file, which are older, and which profile each one would get. Use when a repo has two layout guards, after a seed or project install, or before merging guard copies into one. Reads only.
