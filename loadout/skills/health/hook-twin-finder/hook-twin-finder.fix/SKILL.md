---
name: hook-twin-finder-fix
description: Removes a doubled hook from local settings, keeping the shared copy. Use after hook-twin-finder-report shows twins and the owner says yes, or on "remove the doubled hook". Asks first.
---

# Hook twin finder (fix)

A twin is one script listed in two settings files. This version removes the copy from the local settings file
only, which is the machine's own file and is never committed. The shared file keeps its copy, and the removed line
is kept beside it.

## Steps

1. Run the report first (see hook-twin-finder-report). Show the owner each twin and its cost.
2. Ask, in these words: "Remove the local copy of <script> on <event> from <repo>/.claude/settings.local.json? The
   shared settings keep theirs. The removed line is kept beside the file. Yes or no?" Wait for the answer.
3. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/checks/dupes/dupes.hooks/dupes_hooks.py <repo> --fix
   ```
4. Run the report again. It must say `TWINS in <repo>: 0`. Report:
   ```
   REMOVED: <n> local copies
   kept beside the file: <path the output names>
   now: TWINS 0 | <what is left>
   ```

## Rules

- Never remove a hook from the shared file. This skill touches only the local file.
- Never remove a hook the owner did not see listed.
- If the report shows a twin in the shared file and another in the local file, the shared one is the one kept.

## When

Remove a duplicate hook from a repo's local settings file, so the script runs once, keeping the shared settings copy and a copy of the removed line. Use after hook-twin-finder-report shows twins and the owner says yes, or when someone says "remove the doubled hook". Edits the local settings file, so it asks first.
