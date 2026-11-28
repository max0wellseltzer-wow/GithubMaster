---
name: no-rescue-edit
description: Keep repairs of a failed check separate from the failure instead of editing the check until it passes. Use this whenever a test or gate fails and the quick fix is to adjust the test.
---

# no-rescue-edit

1. Save the failing output to a file unchanged.
2. Decide the cause; if the test is wrong, say why in the file.
3. Put the repair in a separate commit, then run `git log --oneline -n 10 --stat` to confirm the failure record and the repair sit in different commits.
4. Rerun the original test version from a separate worktree to prove the old failure was real.

Parents: reproduce-before-rejudge (original method first) x safe-bulk-edit (scoped edits) x TRIAGE

Status: Method only: not yet tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
