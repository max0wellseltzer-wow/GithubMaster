---
name: ahe-map-refresh
description: Re-checks an outside-method map and lists rows whose status is now wrong. Use when a map predates a big change, or asked 'is our map still true'. Reads only.
---

# AHE map (refresh)

A map goes stale when a piece is renamed or built. This re-checks each row's paths and reports the rows whose status no
longer matches the repo.

## Steps

1. Find the map file (a `MAP.md` with the `idea | where in source | repo's own idea | status | path` header).
2. Check its names:
   `python3 -B {{GHM}}/loadout/skills/vault/research-to-piece/piece_table.py check <map.md>`
3. For each row with status `built` or `here`, confirm its path still exists (`ls <path>`). A missing path makes the row wrong.
4. For each row with status `open`, search the repo for the idea's words. If a piece now does it, the row is wrong.
5. Report in the shape below, and ask whether to update the rows.

## Shape

```
MAP: <file>  <n> rows
WRONG: <idea>: status <was> -> <should be>, because <path or search result>
MISSING: line <n>: <name>
RESULT: map still true | <n> rows to update
```

## Rules

- Read only. Update the rows only after the user's yes.
- A row marked `open` that a piece now does is wrong in the good direction. Say so.
- Keep the report to the wrong rows.

## When

Re-check an existing outside-method map - each row's built or here path must still exist, and each open row must still be open - and list the rows whose status is now wrong. Use when a map is older than the repo's last big change, or when someone asks "is our map still true". Reads only; changes nothing.
