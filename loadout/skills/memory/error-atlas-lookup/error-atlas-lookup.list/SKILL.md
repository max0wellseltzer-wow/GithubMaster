---
name: error-atlas-lookup-list
description: List every error this repo's error atlas holds, newest first, each with the file it edited and the fix that passed. Use when the user asks what errors are known here, wants the error history, or wants to browse past fixes before a hunt. Reads only.
---

# Error atlas lookup (list)

The error atlas keeps one entry per error signature. This prints all of them, so a person can browse the history.
To check one error against the atlas, use the lookup version instead.

## Steps

1. Print the whole atlas, newest first:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.errors/error_atlas.py list .
   ```
2. If the list is long, filter it by one word (case does not matter):
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.errors/error_atlas.py list . | grep -i "<word>" -A2
   ```
3. Count the entries with `python -S -B {{GHM}}/loadout/kits/remember/memory/memory.errors/error_atlas.py list . | grep -c "^20"`
   (each entry starts with its date).
4. Give the report in this shape:

```
ERROR ATLAS LIST
entries:  <count>
newest:   <date and line of the newest>
matching: <the filter word, or all>
shown:    <up to 10 entries: date, line, passed fix>
```

## Rules

- Read only. The atlas is written by the error atlas hook, never by hand.
- No output means the repo has no atlas yet. Say so; do not invent entries.
- Show the command in the "passed" field as it was, even if it looks odd.
