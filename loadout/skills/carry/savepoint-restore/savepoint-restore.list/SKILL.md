---
name: savepoint-restore-list
description: Lists per-prompt savepoints and the files that differ from now. Use when the user asks "what changed since" an earlier prompt, wants to see a savepoint before restoring, or "lost a file". Read only.
---

# Savepoint restore (list)

A savepoint is a snapshot of the whole working tree, taken at each prompt and kept out of the way in git. This
lists them and compares one with the folder now, so a person can see what a restore would change.

## Steps

1. List the savepoints of the repo, newest last, with their age and the prompt each was taken before:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/savepoint/savepoint.prompt/save_point.py list .
   ```
2. Pick a savepoint number `<n>`, and compare it with the folder now:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/savepoint/savepoint.prompt/save_point.py diff <n> .
   ```
   Each line is a file that differs. The first letter says the kind of change (A added, M modified, D deleted).
3. Give the report in this shape:

```
SAVEPOINTS
count:   <savepoints listed>
picked:  <n, the prompt it was taken before, its age>
differs: <count of files, and the first ten>
restore: not done (use savepoint-restore-restore with a yes)
```

## Rules

- Read only. A diff never changes a file.
- No savepoints means the prompt hook is not installed or has not run yet. Say so.

## When

List the working-tree savepoints taken at each prompt, and show which files differ between a savepoint and the folder now. Use when the user asks what changed since an earlier prompt, wants to see a savepoint before restoring it, or lost a file. Reads only.
