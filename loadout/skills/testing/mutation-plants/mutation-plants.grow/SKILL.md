---
name: mutation-plants-grow
description: Writes planted bugs in tests/plants.py and runs them to find test gaps. Use when a repo has few plants, after a bug got past the tests, or asked to 'add mutation tests'.
---

# Mutation plants (grow)

Adds plants to `tests/plants.py`: each one names a bug, the exact text it changes in the code, and the text that
replaces it. Then it runs them. Keep the list short and sharp: one plant per bug that really matters.

## Steps

1. Go to the repo root. Open `tests/plants.py`. Read the `PLANTS` list and its comment.
2. Name three to five bugs the tests must catch. Use real ones first: bugs that shipped, or the rule that
   matters most (a sign, a limit, a rounding, an empty input). Write each as one plain sentence.
3. For each bug, find the one line of code it would change. Copy its exact text: it must occur once in the
   code file, because the plant replaces the first match.
4. Add one tuple per bug to `PLANTS`:
   ```python
   ("<short name of the bug>", "<exact old text>", "<the buggy text>"),
   ```
   Keep the names short. Do not touch the code file.
5. Run the plants:
   ```bash
   python3 -I -B tests/plants.py
   ```
6. For each `MISSED` line, write one test that fails on that bug, and run the plants again.
7. For each `NOT PLANTED` line, the old text is wrong: fix it, then run again.

No model is used. Cost: one test run per plant.

## Report

```
ADDED:    <n> plants: <names>
CAUGHT:   <n> of <m>
MISSED:   <name> -> test added: <file> | still open
RESULT:   PLANTS PASS | PLANTS FAIL
```

## Rules

- Only the plant list and new tests change. Never change the code to make a plant pass.
- One bug per plant. A plant with two bugs hides which test caught what.
- Stop at about twenty plants. More rarely finds more.

## When

Write new planted bugs for a project's plants file, one per bug its tests must catch, then run them to find the gaps. Use when a repo has tests/plants.py with few or no plants, after a bug got past the tests, or when asked to add mutation tests. Edits the plant list only.
