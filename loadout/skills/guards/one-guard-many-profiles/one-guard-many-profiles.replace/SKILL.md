---
name: one-guard-many-profiles-replace
description: Replaces a repo's layout guard with the master file and removes an approved second copy. Use after one-guard-many-profiles-find shows drifted or duplicate copies. Asks first; never deletes unasked.
---

# One guard, many profiles (replace)

This makes the repo carry one layout guard: the master `guard.py`, copied to `.claude/hooks/session_guard.py`, which
picks the project profile from where it sits. The installer replaces an older copy at that place. A seed copy at
`.claude/guard.py` makes the installer refuse, so it has to be removed first, and only with the owner's yes.

## Steps

1. Run `one-guard-many-profiles-find` on the repo first. Show its report.
2. Ask the owner before anything changes, one message: "Replace the layout guard in <repo> with the master copy?
   Also: remove <path> (a second copy)?" Name each file to remove. Wait for an explicit yes for each.
3. Remove a second copy only if the owner said yes for that file:
   ```bash
   rm <repo>/.claude/guard.py
   ```
4. Install the one guard with the project profile:
   ```bash
   python3 -S -B {{GHM}}/loadout/guards/layout/layout.project/install.py <repo>
   ```
   It refuses while `.claude/guard.py` exists. Its message names the file: report it.
5. Verify the copy is the master:
   ```bash
   cmp -s {{GHM}}/loadout/guards/layout/guard.py <repo>/.claude/hooks/session_guard.py && echo "same as master"
   ```
6. Report in this shape:
   ```
   LAYOUT GUARD: one copy, <repo>/.claude/hooks/session_guard.py, profile project
   removed: <path> | none
   verify:  same as master | differs (<reason>)
   works from: the next session
   ```

## Rules

- Never remove a copy the owner did not name. A copy that differs may hold his edits.
- The installer and the removal change the repo's hooks and settings. Ask first, every time.
- Do not add a second layout guard to fix a fault. One guard per repo.

## When

Replace the repo's copy of the layout guard with the one master file, using the project profile, and remove a second copy the owner approves. Use after one-guard-many-profiles-find shows drifted or duplicate copies. Changes hook files and settings, so ask the owner first and never delete a copy unasked.
