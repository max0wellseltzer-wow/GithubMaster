---
name: upkeep-runbook-after
description: Runs every check in config/checks.txt before a change is committed. Use after editing, before a commit, or when asked "is this ready to commit" or to "run the gate". Asks first.
---

# Upkeep runbook (after a change)

The gate runs each command in `config/checks.txt`. All must pass before a commit. The list is protected: this skill
runs it and never edits it. The page of the upkeep vault has the steps.

## Steps

1. Show the owner the checks the gate will run, read only:
   ```bash
   cat <repo>/config/checks.txt
   ```
   If the file is not there, the gate has nothing to run; say so and stop.
2. Ask, in these words: "The gate runs the <n> commands above, one by one. Run it now? Yes or no?" Wait for the answer.
   A failing gate sends the session back to fix it, up to a limit, so run it when the change is ready.
3. Only after a yes:
   ```bash
   python -S -B {{GHM}}/loadout/checks/gate/gate.base/check_gate.py --run
   ```
4. Read the result. A failing command is named. Report:
   ```
   GATE: PASS | FAILED at <command>
   output: <the first line that names the failure>
   ```
5. If the gate says the hooks are not switched on in this clone, the fix is a setting change
   (`git config core.hooksPath .githooks`). Ask first, and do not run it without a yes.

## Rules

- Never edit `config/checks.txt` from this skill. Only an installer adds a line to it.
- Run the gate only after a yes in this conversation.
- A failing check is reported with its name. Do not fix code in this skill.

## When

Run the gate after a change to GithubMaster or a workspace - every command in the repo's config/checks.txt must pass before the change is committed. Use after editing, before a commit, or when someone asks "is this ready to commit" or "run the gate". Runs the listed checks, so it shows the list first and asks before anything else.
