---
name: protected-files-tripwire
description: Reports do-not-edit files that differ from their last commit. Use when a session ends, before a commit, or asked 'were any protected files touched'. Reads only; never reverts.
---

# Protected files tripwire

Some files must not change in a session: the gate's check list, the settings, the rule files. The list is
`config/do-not-edit.txt`. This report compares each listed file with its last commit and says what changed.
It reports. It never undoes, because the owner may have made the change himself.

## Steps

1. Read the list, without the comment and blank lines:
   ```bash
   grep -v '^#' <repo>/config/do-not-edit.txt | grep -v '^$'
   ```
   No list file: say "no protected files listed" and stop.
2. Compare each listed path with its commit. Run from the repo root:
   ```bash
   git status --porcelain -- <path> [<path> ...]
   ```
   Any line is a change: `M` changed, `D` deleted, `??` added and not committed.
3. Name each change, one line per file, and say whether it was made in this session if you know.
4. Report in this shape:
   ```
   PROTECTED FILES: <count> listed, <changed> changed
   <status> <path>
   action: report to the owner. Nothing was reverted.
   ```

## Rules

- Never undo or restore a protected file from here. Report it, and let the owner decide.
- A path with a space in it: quote it in the command. A glob in the list is not expanded by this check; say so.
- Live tripwire: the rule guard, installed by `claude-md-guard`, checks at the end of each session. This report is the same check on demand.

## When

Report any file in the repo's do-not-edit list that differs from its last commit, whether it was changed, deleted or added. Use at the end of a session, before a commit, or when someone asks whether protected files were touched. Reads git state only; changes nothing and never reverts a change.
