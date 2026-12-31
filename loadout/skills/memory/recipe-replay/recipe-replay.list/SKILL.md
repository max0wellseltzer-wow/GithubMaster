---
name: recipe-replay-list
description: Lists the task recipes this clone keeps, with files edited and passing test. Use when asked "which tasks were done before", for recipe history, or what a past solve did. Read only.
---

# Recipe replay (list)

A recipe is one solved task: the prompt as typed, the files edited, the commands run, and the test that passed.
The recipes hook writes them at the end of a reply. This prints them, so a person can see the history.

## Steps

1. Print every recipe this clone keeps:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.recipes/recipes.py list .
   ```
2. If the list is long, filter it by one word:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.recipes/recipes.py list . | grep -i "<word>"
   ```
3. Give the report in this shape:

```
RECIPES
kept:     <count of recipes listed>
matching: <filter word, or all>
shown:    <up to 10: date, the task as typed, the test that passed>
```

## Rules

- Read only. Recipes are kept in the git folder, never in the tree, and never by hand.
- No output means no recipes yet (the hook needs a session that edits files and passes a test).
- Quote the task as typed. Do not reword it.

## When

List the workflow recipes this clone keeps - each task a session solved here, with the files it edited and the test that passed. Use when the user asks which tasks were done before, wants the recipe history, or wants to see what a past solve did. Reads only.
