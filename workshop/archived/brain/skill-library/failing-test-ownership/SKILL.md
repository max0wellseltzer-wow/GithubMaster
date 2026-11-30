---
name: failing-test-ownership
description: Decide whether a failing test fails because of the code, the test or the environment before editing anything. Use this whenever a test goes red after an unrelated change.
---

# failing-test-ownership

1. Rerun the single test alone and note the result.
2. Run `git status` and `git log -3` to see if a peer wrote files.
3. Run it on the previous commit in a worktree.
4. Name the owner, CODE, TEST or ENV, and file no rescue edits to the test until named.

Parents: check-under-concurrent-writers (peer writes versus faults) x rootmend (narrow to root cause) x TRIAGE

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
