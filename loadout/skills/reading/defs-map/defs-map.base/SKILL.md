---
name: defs-map
description: Lists the most referred-to definitions, within a budget, as a map to read first. Use at the start on an unfamiliar repo, on "which functions matter most", or before changing core names.
---

# Definitions map

A map of the names the repo leans on most, ranked by how many other files call, import or reach them.
Made by code, with no model. Read it before you read files.

## Steps

1. Run it on the repo, with a token budget (2000 is the default):
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/index/index.defs/defs_map.py --tokens 2000 --repo <repo>
   ```
2. Read the header line. It says how many of how many definitions were shown.
3. For each file in the map, find the definition's line before you read it:
   ```bash
   grep -n "def <name>\|class <name>" <file>
   ```
   Then read the range around that line.
4. Say which names you took from the map and which you looked up yourself.

## Report

```
MAP:     <shown> of <total> definitions, budget <tokens> tokens
top:     <name> (<file>) x <refs>, <name> (<file>) x <refs>, ...
read:    <file:line range> for each name you opened
```

## Rules

- Names under three letters, test names and names defined in common files are left out by the tool. A name you
  need that is missing from the map is still a name to look up with grep.
- The map reads the code graph when there is one. It can be stale on a repo that changed in the last hour.

## When

List the definitions in a repo that the most other files refer to, cut to a token budget, as the map to read first. Use at the start of work on an unfamiliar repo, when asked which functions or classes matter most, or before a change that touches core names.
