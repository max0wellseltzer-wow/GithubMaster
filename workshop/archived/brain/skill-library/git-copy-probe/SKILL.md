---
name: git-copy-probe
description: Check that code which copies or snapshots the repo handles git's own quirks. Use this whenever a script copies a repo or worktree.
---

# git-copy-probe

1. Make a tiny repo in the scratchpad with a submodule-like folder and a read-only pack file.
2. Run the copy or cleanup script on it.
3. Check for permission errors, leftover files and `.git` metadata copied wrongly.
4. Report each failure with the command that produced it.

Parents: scratch-clean (scoped file deletion) x safe-bulk-edit (avoid unrelated spread) x VERIFY

Status: Method only: not yet tested on this project.
