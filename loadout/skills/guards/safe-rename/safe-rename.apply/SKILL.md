---
name: safe-rename-apply
description: Renames across a repo with --do, after a reviewed dry run and the owner's yes, then checks tools still run. Use when the owner asks to 'rename X across the repo'. Never runs --do without approval.
---

# Safe rename (apply)

This makes the change the plan showed: each linked place is rewritten and a tracked file of that name is moved
with `git mv`. Nothing is committed. The owner commits after he has read the result.

## Steps

1. Run the plan again, so the list is current, and show it to the owner:
   ```bash
   python3 -S -B {{GHM}}/loadout/renameGHM.py <old> <new> --repo <repo>
   ```
2. Ask the owner for a yes, naming the count from the plan. Add `--all` only if he also wants the "same word"
   places changed. Wait for the yes.
3. Apply it:
   ```bash
   python3 -S -B {{GHM}}/loadout/renameGHM.py <old> <new> --repo <repo> --do
   ```
   Add `--all` only if he said so in step 2.
4. Check the repo's pieces still hold. The rename tool says to run this afterwards:
   ```bash
   python3 -S -B {{GHM}}/loadout/doctorGHM.py <repo>
   ```
   Exit 1 names each fault. Report every fault line as it is.
5. Report in this shape:
   ```
   RENAMED <old> -> <new> in <repo>: <count> place(s) changed, <moved> file(s) moved (git mv)
   not changed: <count> (see plan)
   doctor: <count> fault(s) | clean
   next: review with git diff, then commit (owner)
   ```

## Rules

- Never run `--do` without the owner's yes in this session, and never with a plan you did not show.
- Names a program builds at run time are not renamed. Say so.
- Nothing is committed or pushed here.

## When

Make a rename across a repo with the rename tool's --do flag, after a dry run has been reviewed and the owner has said yes, then check the repo's tools still run. Use when the owner asks to rename a name across a repo: it runs the dry run first, shows the places, and asks for a yes before the change. It rewrites many files, so it never runs --do without that approval.
