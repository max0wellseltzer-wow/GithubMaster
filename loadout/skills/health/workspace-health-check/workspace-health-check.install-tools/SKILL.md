---
name: workspace-health-check-install-tools
description: Installs programs a workspace is missing, after a yes. Use when the readiness check reports a missing program, or on "install what is missing". Asks first.
---

# Workspace health check (install tools)

Some pieces run a program that GithubMaster does not ship, such as the graph builder or the output shortener.
This version installs the missing ones with the commands GithubMaster keeps. It never guesses a command.

## Steps

1. Show what is missing, read only:
   ```bash
   python -B {{GHM}}/loadout/readyGHM.py <repo>
   ```
2. If it says `ALL READY`, stop and report that.
3. Ask, in these words: "These programs are missing on this PC: <list>. Install them now? It changes this PC, can
   take minutes, and some installs need a new terminal afterwards. Yes or no?" Wait for the answer.
4. Only after a yes:
   ```bash
   python -B {{GHM}}/loadout/readyGHM.py <repo> --install-tools
   ```
5. Read what it says is still missing. A program installed by winget may only work in a new terminal: say so.
6. Run the readiness check again and report:
   ```
   INSTALLED: <list, or none>
   STILL MISSING: <list, or none>
   note: <a new terminal is needed for ..., or none>
   ```

## Rules

- Never install without a yes in this conversation.
- A program with no install command is told to the owner, never guessed.
- Do not change the stacks or presets while installing; this step only installs programs.

## When

Install the programs a workspace needs that are missing on this PC, using the install commands GithubMaster keeps, after the owner says yes. Use when the readiness check reports a missing program, or when someone says "install what is missing". Installs software on this PC, so it asks first and runs only after a yes.
