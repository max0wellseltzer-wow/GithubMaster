---
name: recipe-replay-match
description: "Finds a past recipe for a similar task: files edited and the test that passed. Use when a task looks done before, or the user says 'we did this before'. A lead, not an order. Reads only."
---

# Recipe replay (match)

A new task that is like a past one can skip the search: the recipe names the files and the test. This asks the
recipe store for the best match for the new task, and shows it only when the words overlap enough.

## Steps

1. Take the new task exactly as the user typed it. A prompt with fewer than three real words gets no match.
2. Ask the store for the best recipe:
   ```bash
   python -S -B {{GHM}}/loadout/skills/memory/recipe-replay/recipe_find.py . "<the new task, as typed>"
   ```
3. If it prints a recipe, open each file it names and check it still exists and still fits the task. Then run the
   test it names, before any change.
4. If it prints NO RECIPE, search the repo the usual way. Do not wait on the store.
5. Give the report in this shape:

```
RECIPE MATCH
task:     <the new task>
recipe:   <the old task, its date, and the overlap the store gave>
files:    <files named, and whether each still exists>
test:     <the test to run first>
verdict:  USED | CHECKED-AND-OFF | NONE
```

## Rules

- A recipe is a lead, never an order. The new task may differ in one word that matters.
- Read only. The match never edits or deletes a recipe.
- Say "not a git repo" in the report if the store cannot be found.

## When

Find the past recipe for a task like the new one - the files a past session edited and the test that passed. Use at the start of a task that looks like one done before, or when the user says this was done before. Gives a lead, not an order. Reads only.
