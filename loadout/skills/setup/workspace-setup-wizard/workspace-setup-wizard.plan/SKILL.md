---
name: workspace-setup-wizard-plan
description: Interviews the owner, picks a start, stack or preset and shows what would install. Use when asked to 'set up this repo', 'make this folder a workspace' or 'what should I install here'. Plans only.
---

# Workspace setup wizard (plan)

A workspace is a folder that Claude sessions work in, with guards, checks and tools added to it. GithubMaster
has three kinds of start for a new folder, and stacks and presets for a folder that exists. This version asks,
chooses, and shows the plan. It changes nothing.

## Steps

1. Ask the owner these questions, one at a time:
   - Is the folder new, or does it already exist as a git repo? (A new folder needs `git init` first for a
     stack or preset.)
   - What is it for, in one sentence?
   - How long will it live? A throwaway question (prototype), a small tool that needs nothing afterwards (seed),
     or a project to grow (project).
2. Pick the choice from the answers:
   - A throwaway, one question: a prototype. Stop here and say the start-tier skill does it.
   - A new folder that must run without upkeep: a seed. Say the start-tier skill does it.
   - An existing folder, or a project that grows: a stack or a preset. Continue.
3. Show the choices with the guide, read only:
   ```bash
   python -B {{GHM}}/loadout/applyGHM.py
   python -B {{GHM}}/loadout/presets/presetGHM.py list
   ```
4. For a stack, show its plan. Nothing is installed:
   ```bash
   python -B {{GHM}}/loadout/applyGHM.py <repo> <stack> --plan
   ```
   For a preset, show it and check this PC:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py show <preset>
   ```
5. Report in this shape:
   ```
   FOLDER: <path> (new | existing git repo)
   CHOICE: stack <name> | preset <name>, because <one line>
   WOULD INSTALL: <the pieces from the plan, or the preset's count>
   NEEDS: <programs missing on this PC, or none>
   next: workspace-setup-wizard-apply after a yes
   ```

## Rules

- This version installs nothing and runs no installer.
- Do not choose a preset the owner did not agree to. Offer two at most, with the reason for each.
- A `BY HAND` step from the preset is a step the owner does. Name each one in the report.

## When

Interview the owner about a folder that should become a Claude workspace, pick the start, stack or preset that fits, and show exactly what would be installed. Use when someone says "set up this repo", "make this folder a workspace" or "what should I install here". Installs nothing - it only plans. To install after the owner agrees, use workspace-setup-wizard-apply.
