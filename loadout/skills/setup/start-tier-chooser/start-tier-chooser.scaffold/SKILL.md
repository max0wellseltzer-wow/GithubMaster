---
name: start-tier-chooser-scaffold
description: Creates the chosen prototype, seed or project folder with a purpose line. Use when the owner has chosen and asks to create it, or says 'start the new project'. Asks first.
---

# Start tier chooser (scaffold)

This version creates the folder. It runs the one start the owner chose, with the purpose the owner gave. Each
start refuses a folder that is not empty, and none commits or pushes.

## Steps

1. Confirm the start and the folder. If the start is not chosen yet, run start-tier-chooser-choose first. Ask for
   the folder path and a one-sentence purpose.
2. Ask, in these words: "Create a <start> at <folder> with the purpose '<purpose>'? It creates new files and
   nothing is committed. Yes or no?" Wait for the answer.
3. Only after a yes, run the start that was chosen:
   - prototype:
     ```bash
     python -B {{GHM}}/loadout/starts/prototype/prototype.base/prototype.py <folder> --purpose "<purpose>"
     ```
   - seed:
     ```bash
     python -B {{GHM}}/loadout/starts/seed/seed.base/seed.py <folder> --purpose "<purpose>"
     ```
   - project (add `--name <package>` if the owner gives a Python name; add `--no-graph` only if asked):
     ```bash
     python -B {{GHM}}/loadout/starts/project/project.base/new_project.py <folder> --purpose "<purpose>"
     ```
4. Read the last line the start prints. It says what was created and that nothing was committed.
5. Report:
   ```
   CREATED: <start> at <folder>
   purpose: <purpose>
   first read: <the file the start names, or the one file for a prototype>
   nothing committed, nothing pushed
   ```

## Rules

- Never create a folder without a yes in this conversation.
- A folder that is not empty is refused by every start. Do not empty or delete one to make room.
- A prototype is one file. Do not add rules to it; if the owner wants rules, that is a seed or a project.

## When

Create a new folder as the chosen start, a prototype, a seed or a project, with a one-sentence purpose, after the owner says yes. Use when the owner has chosen a start and asks to create the folder, or says "start the new project" or "make the prototype folder". Creates a new folder and files, so it asks first.
