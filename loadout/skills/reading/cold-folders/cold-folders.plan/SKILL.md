---
name: cold-folders-plan
description: Shows folders no commit touched in a year (or N days); changes nothing. Use when old vendored code, archives or experiments clutter searches, or asked 'which folders are cold'.
---

# Cold folders (plan)

Lists folders no commit has touched recently. It writes nothing. To hide them from searches, read the plan, then
use `cold-folders-hide`.

## Steps

1. Run the plan. The defaults are a year (365 days) and at least 5 files:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/index/index.cold/cold_files.py <repo> --days 365 --min 5
   ```
2. Read each folder in the plan: its files and its last commit.
3. Check each one is really unused. A cold folder can still be read on purpose (docs, a frozen spec).
4. Report. Ask the owner which folders, if any, to hide next.

## Report

```
COLD:    <n> folders, <n> files (window <days> days)
folders: <path> - <files> files - last commit <date>
note:    <folders the owner should keep visible, if any>
state:   nothing written
```

## Rules

- This skill writes nothing. The plan may say "nothing written"; that is the expected result.
- A folder is cold because of commit dates, not because it is unused. Say so in the report.

## When

Show the folders in a repo that no commit has touched for a year (or N days), with their file counts and last commits, and change nothing. Use when a repo holds old vendored code, frozen archives or past experiments that clutter searches, or when asked which folders are cold.
