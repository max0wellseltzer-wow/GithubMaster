---
name: research-to-piece-table
description: Turns a research survey into a finding-to-piece table. Use after a survey of tools, papers or repos, or on "what did we take from this". Shows it and asks before saving.
---

# Research to piece (table)

A survey is only useful if each finding leads to what was built from it, or to the reason it was not. This builds that
table, one row per finding, and names the repo path each built piece lives at.

## Steps

1. Ask for the survey file. Read its findings, one at a time, and list each one with its source.
2. For each finding, look for the repo piece it became. Search the repo for the name, not for the source:
   `grep -rln "<key word>" loadout/ .claude/ | head -20`. Use the repo path as the proof.
3. Write the table in this shape:
   ```
   | finding | source | became |
   |---|---|---|
   | <what the finding says, short> | <author or link> | `<piece or path>` - <one line> |
   ```
   A row with no piece says why, after a dash: "left: <reason>". Never leave the cell empty.
4. Under the table, add a `## Left, and why` section with the findings that were not built.
5. Check the names: `python3 -B {{GHM}}/loadout/skills/vault/research-to-piece/piece_table.py check <table.md>`. Fix every MISSING line.
6. Show the table and ask: "Save this table to <path>?" Propose the survey's folder. Save only after a yes.

## Rules

- A name in backticks must be a real path or piece name in the repo. If it is not built yet, write "left" instead.
- One row per finding, not per source. A source with three findings has three rows.
- Do not claim a piece was built from a finding unless the piece's own file says so.

## When

Turn a research survey into a finding-to-piece table - each finding, its source, and the repo piece, file or tool it became (or "left, and why") - so every idea in the survey has a traceable place in the repo. Use after a survey of outside tools, papers or repos, or when someone asks "what did we take from this". Shows the table first and asks before saving.
