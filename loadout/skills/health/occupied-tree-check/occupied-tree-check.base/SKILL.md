---
name: occupied-tree-check
description: Lists uncommitted work already in a folder, maybe another session's, before you write. Use before starting work there, when files change on their own, or asked 'is anyone else working here'. Reads only.
---

# Occupied tree check

Two sessions in one folder overwrite each other. A folder with uncommitted work may be in use by another session, or
by the owner. This check lists that work before anything is written.

## Steps

1. List the uncommitted files, read only:
   ```bash
   git -C <repo> status --porcelain
   ```
2. Ask the doctor's own wording, read only. It uses the startup case, as a new session would:
   ```bash
   python -B -c "import sys; sys.path.insert(0, '{{GHM}}/loadout'); import doctorGHM; from pathlib import Path; print(doctorGHM.occupied(Path(sys.argv[1]), {'source': 'startup'}) or 'CLEAN: no uncommitted work')" <repo>
   ```
3. Report in this shape:
   ```
   FOLDER <repo>: OCCUPIED (<n> files) | CLEAN
   files: <the first ten lines of status, or none>
   next: <nothing | do not write here; start the work in its own worktree, after the owner agrees>
   ```

## Rules

- Read only.
- If it is occupied, do not write to the folder. Say that the work may be the owner's own, not another session's.
- Starting in a separate worktree is the owner's choice. Ask before creating one.

## When

Check whether a folder already holds uncommitted work, which may be another session's, before writing to it, and list the files. Use before starting work in a folder, when files seem to change on their own, or when someone asks "is anyone else working here". Reads only and changes nothing.
