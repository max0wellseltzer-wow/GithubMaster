---
name: twin-edit-trap-check
description: Checks whether hook files are copies that drifted from GithubMaster's source. Use before editing a hook, when a fix seems not to take effect, or asked 'did I edit the right file'. Reads only.
---

# Twin edit trap check

A hook exists twice: the source under GithubMaster's loadout folder and the copy in the workspace's
`.claude/hooks`. Claude Code runs the copy. An edit to the copy is lost when the copy is put back, and an edit to a
copy that drifted from the source is a fix that never reached the source. This check finds the drift.

## Steps

1. Run the doctor on the workspace, read only. Do not add `--start`: that version puts copies back.
   ```bash
   python -B {{GHM}}/loadout/doctorGHM.py <repo>
   ```
2. Pick out the lines that start with `differs` (a copy is not the source now) and `twice` (a script runs twice).
3. For each `differs` line, find the source by its file name under the GithubMaster loadout folder:
   ```bash
   find {{GHM}}/loadout -name "<file name>" -not -path "*/__pycache__/*"
   ```
   Then compare the two, read only:
   ```bash
   diff <repo>/.claude/hooks/<file name> <source path>
   ```
4. Report in this shape:
   ```
   TRAP in <repo>: CLEAN | <n> copies differ
   differs: <file name>: the copy has <n> lines the source lacks, or lacks <n> the source has (from the diff; a diff does not show which file is newer)
   twice: <names, or none>
   rule: edit the source under loadout/, then apply the stack again so the copy is put back
   ```

## Rules

- Read only. Never copy the source over the copy, or the copy over the source, from this check.
- Say which file is the one to edit: the source, never the copy.
- A `differs` copy may hold an edit someone made in the workspace. Report it; the owner decides.

## When

Check whether a workspace's hook files are copies that differ from GithubMaster's source, so an edit made to a copy would never run or would be lost. Use before editing a hook or a guard, when a fix seems not to take effect, or when someone asks "did I edit the right file". Reads only and changes nothing.
