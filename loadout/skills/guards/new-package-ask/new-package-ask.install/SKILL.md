---
name: new-package-ask-install
description: Installs a hook that stops at the first file of a new src/ package and asks the owner. Use when a repo keeps getting packages that repeat old ones, or the owner asks for that question. Asks first.
---

# New package ask (install)

This adds the hook that asks the owner before a new package is written. It refuses nothing itself: the session
stops, the owner is asked with the packages the repo has and the closest by name, and he decides.

## Steps

1. Ask the owner first, in one line: "Install the new-package question into <repo>? It adds a hook to
   .claude/settings.json and a file to .claude/hooks/." Wait for a yes.
2. Install it:
   ```bash
   python3 -S -B {{GHM}}/loadout/guards/rebuild/rebuild.notice/install.py <repo>
   ```
   It is safe to run again. It needs no other piece; with a ledger from the other guards it also shows their refusals.
3. Check it: run `new-package-ask-check` against the same repo. The result must say "would ask: yes".
4. Report in this shape:
   ```
   NEW PACKAGE ASK INSTALLED in <repo>
   hook:   .claude/hooks/rebuild_notice.py (PreToolUse Write)
   check:  would ask: yes | no (reason)
   works from: the next session
   ```

## Rules

- Do not install without the owner's yes. Do not edit `.claude/settings.json` by hand.
- The hook only asks about the first file of a new folder under `src/`. Say so; it is not a guard on every file.
- If the install prints an error, report the error text as it is.

## When

Install the hook that stops a session at the first file of a new package under src/ and asks the owner, naming the packages the repo already has. Use when a repo keeps getting new packages that repeat old ones, or when the owner asks for the new-package question to be asked. Changes the repo's settings, so ask the owner first.
