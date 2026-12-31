---
name: dead-ends
description: Lists past searches that found nothing, with dates. Use before a search that may have been tried, when a file or name is not found, or on "what was already looked for".
---

# Dead ends

The absent-search hook writes down each Glob or Grep with no hit, and each Read of a file that does not exist, in
the repo's `.claude/absent.jsonl`. This skill reads that record. It changes nothing.

## Steps

1. Read the record from the repo's root:
   ```bash
   cd <repo> && python3 -S -B {{GHM}}/loadout/kits/find/recall/recall.absent/absent.py list
   ```
   One line per entry: its date, then what was searched (tool, pattern, path or glob).
2. If the list is empty, check whether the hook is installed: `grep -n absent.py <repo>/.claude/settings.json`.
   If it is not, say that there is no record, not that nothing was missed.
3. Before a search for a name, check whether the list holds it. If it does, say so, and search once more: the
   file may exist now. A search that found something later clears its entry.
4. Report.

## Report

```
DEAD ENDS: <n> entries
recent:    <date> <what was searched>, ...
hook:      installed | not installed (no record)
next:      <the search to run, or none>
```

## Rules

- Reads only. Entries are cleared by the hook itself, not by hand.
- An entry is a lead, not proof. The thing may have been added since.
- Entries older than the tool's day limit are dropped by the tool; do not invent older ones.

## When

Show the searches that sessions in this repo ran and that found nothing, with their dates, so a missing file or function is not searched for again blindly. Use before a search that may have been tried before, when a file or name is not found, or when asked what was already looked for.
