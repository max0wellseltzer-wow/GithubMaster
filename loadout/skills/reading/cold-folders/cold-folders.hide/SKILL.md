---
name: cold-folders-hide
description: Hides cold folders from Glob and Grep via a block in .ignore, or removes it. Use when the owner has read the cold-folders plan and named folders, or asks to 'undo a hide'.
---

# Cold folders (hide)

Writes one block into the repo's `.ignore` so ripgrep-based searches skip the cold folders. Files stay on disk,
and reading one by its path still works. This is a file change, so the owner decides.

## Steps

1. Run `cold-folders-plan` and show the owner the folders.
2. Ask: "Hide these N folders in `<repo>/.ignore`? Their files stay on disk and can still be opened by path." Wait
   for a yes.
3. Write the block:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/index/index.cold/cold_files.py <repo> --days 365 --min 5 --write
   ```
4. Check the block is there and says what it hides:
   ```bash
   cat <repo>/.ignore
   ```
5. To undo, after the owner's yes:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/index/index.cold/cold_files.py <repo> --undo
   ```
   It removes exactly its own block and nothing else.

## Report

```
HIDDEN:  <n> folders in <repo>/.ignore
kept:    <folders the owner kept visible>
undo:    cold_files.py <repo> --undo
```

## Rules

- Write only after the owner has named the folders. Never hide a folder the owner did not see in the plan.
- `--write` hides every folder in the plan; it cannot leave one out. If the owner keeps a folder visible, do not
  run `--write`: say so and ask whether to write the block by hand without that folder (same markers, so `--undo` still works).
- A repo with no git history, or no cold folder, gets nothing written. Say so.

## When

Hide the cold folders of a repo from Glob and Grep searches by writing them into its .ignore file, in a block of their own, or take that block out again. Use only after the owner has read the cold-folders plan and named the folders, or when they ask to undo a hide.
