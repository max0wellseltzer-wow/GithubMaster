---
name: start-tier-chooser-choose
description: Chooses prototype, seed or project for a new folder, with reasons. Use before creating a folder for Claude work, or asked 'should this be a prototype, a seed or a project'. Creates nothing.
---

# Start tier chooser (choose)

GithubMaster has three starts for a new folder. Each adds a different amount of rules, and the wrong one costs
either rules that a throwaway does not need, or no rules for a thing that will grow.

## Steps

1. Ask these questions, one at a time:
   - Is this to answer one question, and could it be thrown away this week? (prototype)
   - Must it run later with no upkeep, as one small tool with its tests? (seed)
   - Will it grow into a coding project with a layout, many files and its own tests? (project)
2. Pick the start from the answers. The rule of thumb:
   | Start | Answer it fits | What lands |
   |---|---|---|
   | prototype | one question, one file, no rules | one `<name>.py` with its docstring; nothing else |
   | seed | a small tool that needs nothing afterwards | about 17 files: a guard, a test, settings, git init |
   | project | a growing coding project | the project layout, starter files, tests, the project stack |
3. If two fit, name both and say which one the owner's answer points to, and why.
4. Show the choice in this shape:
   ```
   START: prototype | seed | project
   because: <the owner's answer, in one line>
   lands: <what it adds, from the table>
   next: start-tier-chooser-scaffold after a yes, with a folder name and a one-sentence purpose
   ```

## Rules

- Read only. This version creates no folder.
- A prototype refuses a folder that is not empty. Say so if the owner names an existing one.
- A prototype that later earns its keep is promoted, never upgraded in place. Name promote-prototype for that.

## When

Choose the right start for a new folder, prototype, seed or project, from a few answers about how long it lives and what it must do, with the reason for the choice. Use before creating a new folder for Claude work, or when someone asks "should this be a prototype, a seed or a project". Reads only and creates nothing; to create the folder, use start-tier-chooser-scaffold after a yes.
