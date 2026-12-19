---
name: what-changed-since-check
description: List the files in a repo that are new, changed or gone since a named job last digested them, without recording anything. Use when a nightly job, an index or a summary must know what to redo, or when someone asks what changed since the last run.
---

# What changed since (check)

Compares the repo's files with the hashes a named job kept at its last run. Reads only. To record that the job
has handled them, use `what-changed-since-mark` after the job is done.

## Steps

1. Pick the job's name. Use the same short name on every run, e.g. `nightly-index`.
2. List what changed:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/index/index.hash/digests.py changed <job> --repo <repo>
   ```
   One line per file: `new`, `changed` or `gone`. The tool exits 1 when nothing changed, so check the code with
   `; echo $?` after it.
3. Group the list by folder and count each kind.
4. Hand the list to the job, or report it.

## Report

```
JOB:     <job>  (<repo>)
new:     <n>   changed: <n>   gone: <n>
files:   <first ten paths>, and <n> more
state:   nothing changed | changes listed, not yet marked
```

## Rules

- This skill never runs `mark`. Marking is the job's last step, after it has handled the files.
- The first run for a new job name lists every file as new. That is correct.
- Files are the ones git lists, tracked and untracked, less what `.gitignore` leaves out.
