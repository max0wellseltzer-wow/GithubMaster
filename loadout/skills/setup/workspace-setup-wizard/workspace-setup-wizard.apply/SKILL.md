---
name: workspace-setup-wizard-apply
description: Installs the chosen stack or preset after showing the plan and a yes. Use on "go ahead and set it up" or to apply a stack or preset to a repo. Changes files, asks first.
---

# Workspace setup wizard (apply)

This version installs. It runs the plan first, shows it, and installs only after the owner says yes. A repo's
installed pieces are recorded in its workspace settings, and applying again only adds.

## Steps

1. Run the plan first, read only (workspace-setup-wizard-plan does the interview):
   ```bash
   python -B {{GHM}}/loadout/applyGHM.py <repo> <stack> --plan
   ```
   For a preset, use `python -B {{GHM}}/loadout/presets/presetGHM.py show <preset>` instead.
2. Ask, in these words: "Install <stack or preset> into <repo>? It adds files under .claude and the repo's
   settings, and it can install programs on this PC. Yes or no? Should programs be installed too?" Wait.
3. Only after a yes, install. A stack:
   ```bash
   python -B {{GHM}}/loadout/applyGHM.py <repo> <stack>
   ```
   Add `--install-tools` only if the owner said yes to programs. A preset:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py apply <preset> <repo>
   ```
   Add `--install-tools` the same way. Add `--local` only if the owner wants the change kept out of git.
4. Read the output. Note every `MISSING` and every `BY HAND` line.
5. Report:
   ```
   INSTALLED: <stack or preset> into <repo>
   pieces: <n>; programs installed: <list or none>
   MISSING: <list or none>
   BY HAND: <list or none>
   next: start a new session in the repo; the banner shows what is still missing
   ```

## Rules

- Never install without a yes in this conversation, and never with `--install-tools` unless the owner said so.
- A preset replaces the steps and limits of the previous one, and does not remove its pieces. Say so when the
  repo had a preset before.
- A new folder must be a git repo first (`git init`). Do that only with a yes.
- Applying again later is the update. It only adds.

## When

Install the chosen stack or preset into a repo, after showing the plan and getting a yes, so the folder becomes a Claude workspace. Use when the owner says "go ahead and set it up" after a plan, or asks to apply a stack or preset to a repo. Changes the repo's files and settings and may install programs, so it asks first.
