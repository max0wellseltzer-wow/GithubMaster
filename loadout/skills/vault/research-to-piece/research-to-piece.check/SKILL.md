---
name: research-to-piece-check
description: "Checks a finding-to-piece table: every named piece or file must exist. Use when a survey table is old, before citing it, or asked 'is this table still right'. Reads only."
---

# Research to piece (check)

A table that names a piece that was renamed or deleted misleads the next reader. This checks each name in the table
against the repo, and reports the rows that point at nothing.

## Steps

1. Find the table: the file with the `finding | source | became` header.
2. Run the check:
   `python3 -B {{GHM}}/loadout/skills/vault/research-to-piece/piece_table.py check <table.md>`
3. Read the `MISSING` lines. Each names the line and the name.
4. For each missing name, search for a renamed piece with `grep -rln "<key word>" loadout/ | head`.
5. Report in the shape below.

## Shape

```
TABLE: <file>  <rows> rows checked, <n> names
MISSING: line <n>: <name>  (renamed to <path> | gone - row must say left)
RESULT: all names found | <n> names need a fix
```

## Rules

- Read only. Do not edit the table here; ask the user first, with the list of changes.
- A name that is not a path or a piece is not checked. Say so if it matters.

## When

Check an existing finding-to-piece table against the repo - every backticked piece, file or command name must exist - and list each row that points at nothing. Use when a survey table is old, before citing it, or when someone asks "is this table still right". Reads only.
