---
name: savepoint-restore-restore
description: Restores files (all or named paths) from a savepoint after showing what would change. Use when a change went wrong and the user says 'put it back' or 'undo that'. Asks first; the restore can be undone.
---

# Savepoint restore (restore)

A restore overwrites working files with the state a savepoint held. The tool first takes a savepoint of the folder
as it is now, so the restore itself can be undone. This shows the change, asks, and then restores.

## Steps

1. List the savepoints and pick one, with the diff against the folder now:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/savepoint/savepoint.prompt/save_point.py list .
   python -S -B {{GHM}}/loadout/kits/remember/savepoint/savepoint.prompt/save_point.py diff <n> .
   ```
2. Decide the scope: the whole folder, or only the paths named (a path is a file or a folder inside the repo).
3. Show the user what would change: the files, and how many. Say that the folder is saved first and can be undone.
   Ask: "Restore savepoint <n> now? (yes or no)". Stop and wait for yes.
4. On yes, run it from the repo root. Give the paths only when the scope is partial:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/savepoint/savepoint.prompt/save_point.py restore <n> [path ...]
   ```
5. The first line it prints says how many files went back, and the savepoint number that undoes it. Keep that number.
6. Give the report in this shape:

```
SAVEPOINT RESTORED
savepoint: <n>
scope:     whole folder | <paths>
restored:  <count of files>
undo:      restore <number from the printout>
```

## Rules

- Ask before every restore. It overwrites working files.
- Never restore a savepoint that does not exist; the tool refuses it, and so must the skill.
- Files made since the savepoint are left in place. Say so, and name them.

## When

Put the working files back as one savepoint had them, or only the paths named, after showing exactly what would change. Use when a change went wrong and the user wants the earlier state back. Asks before it writes; a savepoint is taken first so the restore can be undone.
