---
name: name-distance-lint-code
description: Finds names one character apart, such as load_row and load_rows. Use when a module adds or renames names, or a code review asks for "clearer names". Read only.
---

# Name distance lint (code)

Two names one letter apart in the same module invite a wrong call: the one meant and its neighbour. This reads the
names each file defines and lists the pairs that are one character apart.

## Steps

1. Run the lint on the source files you want checked (one or many):
   ```bash
   python -S -B {{GHM}}/loadout/skills/memory/name-distance-lint/name_distance.py code <source file> [<source file> ...]
   ```
2. Read the result. Exit 0 means no pair. Exit 1 prints each pair with the file or files each name came from.
3. For each pair, check the calls. A pair across two files is a risk only where both are imported in one place.
4. Give the report in this shape:

```
NAME DISTANCE (code)
files:  <files checked>
pairs:  <count>
list:   <each pair with its files, or none>
risk:   <pairs that meet in one import, or none>
```

## Rules

- Read only. Renaming a function is a code change the owner asks for.
- The script reads definitions only: `def`, `class` and top-level `NAME =`. Names made in loops are not seen.

## When

Find function, class and top-level names one character apart in source files, such as load_row and load_rows, before they are read or called by mistake. Use when a module adds or renames names, or when a code review asks for clearer names. Reads only.
