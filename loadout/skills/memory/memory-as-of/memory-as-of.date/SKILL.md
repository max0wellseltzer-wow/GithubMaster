---
name: memory-as-of-date
description: Show what an indra memory file said on an earlier date, by undoing every change dated after that day. Use when the user asks what a fact was on a given day, or when a memory change needs to be traced by date. Reads only.
---

# Memory as of (date)

A memory file kept in indra's change-log form records each change with a date and a reason. Undoing the changes
dated after a day gives the file as it stood that day. The changelog tool does this from its own rows.

## Steps

1. Run the date view for the whole file, or for one item:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.changelog/changelog.py asof <memory file> <YYYY-MM-DD>
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.changelog/changelog.py asof <memory file> <YYYY-MM-DD> <item>
   ```
2. Check the file's own form first, if the answer looks wrong:
   ```bash
   python -S -B {{GHM}}/loadout/kits/remember/memory/memory.changelog/changelog.py check <memory file>
   ```
3. Say what the file held on that day, and which later changes were undone to get there. A row dated only with a
   day counts as the end of that day.
4. Give the report in this shape:

```
MEMORY AS OF (date)
file:     <memory file>
date:     <YYYY-MM-DD>
item:     <item, or all>
check:    OK | FAULTS <count>
answer:   <values as they stood that day>
undone:   <changes after that day, count and newest>
```

## Rules

- Read only. The asof command prints; it does not write the file.
- A fact that had no row before a date reads the same at every earlier date. Say so when it matters.
- For a file with commit ids instead of dates, use memory-as-of-commit.
