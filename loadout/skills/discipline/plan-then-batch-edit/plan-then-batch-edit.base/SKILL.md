---
name: plan-then-batch-edit
description: Lists every file and function to change before the first edit, then edits in few steps and tests once. Use when asked to 'rename X to Y everywhere' or update all imports, callers and tests.
---

# Plan, then batch the edits

Edits made one by one, each with its own check, cost more steps and get redone when one of them was wrong.
Writing the whole list first lets the edits go in together.

## Steps

1. Write the edit list before any edit. One line per change:
   `<file> | <function or section> | <what changes, in five words or fewer>`
2. Look at the list. Fix any line that touches a file you have not read, by reading it first.
3. Make all the edits in as few steps as you can. Put every edit to one file into one step.
4. Check once, after the last edit, with the narrowest check that covers the list.
5. If the check fails, fix the failing line, then check again. Do not restart the list.

## Rules

- No edit before the list. A change that was not on the list is added to the list first.
- The list is short. More than about ten lines means the task should be split: say so and ask.
- Say one line when done: `EDITS: <n> lines in <m> files; CHECK: <result>`.

## When

Use for any rename or change across several files or functions (rename X to Y everywhere, update every import, caller and test) - before the first edit, write one short list of every file and function to change and how, then make the edits in as few steps as possible and run the tests once. Narrower than drill-mode.
