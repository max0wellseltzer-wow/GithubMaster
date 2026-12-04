---
name: name-distance-lint-memory
description: Find two memory ids one character apart in an indra memory file, such as cost and costs, which a reader or a model can mix up. Use when a memory file is changed, when ids look alike, or before a memory is trusted. Reads only.
---

# Name distance lint (memory)

Two ids that differ by one letter are easy to confuse: the one that was meant, and its neighbour. An indra memory
file keeps one value per id, so a mix-up gives the wrong value with no error. This finds those pairs.

## Steps

1. Run the lint on each memory file:
   ```bash
   python -S -B {{GHM}}/loadout/skills/memory/name-distance-lint/name_distance.py memory <memory file> [<memory file> ...]
   ```
2. Read the result. Exit 0 means no pair. Exit 1 prints each pair with the file it is in.
3. For each pair, say which name is the clearer one and what a rename would touch. Do not rename here: the owner
   decides, because a rename changes every row that uses the id.
4. Give the report in this shape:

```
NAME DISTANCE (memory)
files:  <files checked>
pairs:  <count>
list:   <each pair, or none>
rename: <the owner's decision needed, or none>
```

## Rules

- Read only. Never rename an id in this skill.
- A pair is not always a bug. Say when two ids are meant to be different and only look alike.
