---
name: hook-twin-finder-report
description: Finds hooks registered twice so they run twice, and what each costs. Use when session start feels heavy, after hooks were copied in, or asked 'is any hook running twice'. Reads only.
---

# Hook twin finder (report)

Claude Code runs a hook from each settings file that lists it, so a script listed twice runs twice. A start hook
then puts its whole output into every request twice. This report finds those twins and their cost.

## Steps

1. Run the finder on the repo folder:
   ```bash
   python -B {{GHM}}/loadout/checks/dupes/dupes.hooks/dupes_hooks.py <repo>
   ```
2. Read each twin line. It names the script and the event, and what the twin adds in bytes to a start.
3. Report in this shape:
   ```
   TWINS in <repo>: <n>
   <script> on <event>: runs twice, adds <bytes> bytes (~<tokens> tokens) to every <event>
   start cost: <total bytes> bytes per start, or none
   next: hook-twin-finder-fix, after a yes
   ```
   If there are none, say `TWINS in <repo>: 0`.

## Rules

- Read only.
- A twin is not always wrong: say which settings file each copy lives in, so the owner can judge.
- The shared settings file is not edited by this skill, in either version.

## When

Find hooks that run twice in a repo, the same script registered in two settings files under different paths, and say what each costs on every start or call. Use when a session start feels heavy, after hooks were copied in, or when someone asks "is any hook running twice". Reads only; to remove a twin, use hook-twin-finder-fix.
