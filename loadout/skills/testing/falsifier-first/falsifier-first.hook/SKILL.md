---
name: falsifier-first-hook
description: Installs a hook requiring a Falsifier line before a change and running it before the reply ends. Use when the manual habit keeps slipping or a repo wants it enforced. Asks first.
---

# Falsifier first (hook)

This version makes the habit mechanical. A hook reads each prompt and, if the session changes files and never
named a falsifier, sends the reply back once. The rules are the same as `falsifier-first-manual`.

## Cost and effect (say this, then ask)

- Every prompt gets two more lines of context (about 193 bytes), always.
- A session that changed files and skipped the falsifier gets one extra turn.
- Nothing runs at session start. Nothing is sent to a model by the installer.
- Ask the user: "Install the decider hook into <repo>? It adds about 193 bytes to every prompt." Wait for yes.

## Steps

1. Confirm the repo is a git repo: `git -C <repo> rev-parse --show-toplevel`.
2. Install (writes files in the repo only):
   ```bash
   python3 -B {{GHM}}/loadout/kits/test/lift/lift.decider/install.py <repo>
   ```
3. Check the install: `.claude/settings.json` in the repo now names `decider.py` under both
   `UserPromptSubmit` and `Stop`, and `.claude/hooks/decider.py` exists.
4. Run the installer's own test:
   ```bash
   python3 -B {{GHM}}/loadout/kits/test/lift/lift.decider/install.py --selftest
   ```
5. For each change: before the edit, write `Falsifier: <command>` in your reply and run that command on the untouched code; note the result. After the edit, run the same command again, unchanged, and report both results. The falsifier is the cheapest command that would fail if the change were wrong. The reply ends with the Falsifier line and its result.
6. Report the install result and the selftest line.

## Undo (print it, do not run it)

Show the user these steps and let them run them:
- remove the `decider.py` entries from `<repo>/.claude/settings.json`
- delete `<repo>/.claude/hooks/decider.py` and `<repo>/.claude/hooks/recipes.py`

## Rules

- Ask before installing. Never install into a repo the user did not name.
- The hook is a check on the reply, not on the code: a falsifier that cannot fail still passes.

## When

Install the decider hook so every session must name a Falsifier line before a change and run it before the reply ends; a session that skips it is sent back once. Use when the manual falsifier habit keeps slipping, or when a repo wants the check enforced. Asks first - adds a line to every prompt.
