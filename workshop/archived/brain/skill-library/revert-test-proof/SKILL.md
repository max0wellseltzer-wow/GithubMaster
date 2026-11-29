---
name: revert-test-proof
description: Prove a change matters by reverting it in a throwaway worktree and watching the test fail. Use this whenever a new test claims to cover a fix.
---

# revert-test-proof

1. Show what the fix changed, without touching anything, with `git show --stat --format="%h %s" HEAD`. It names the code files and the new test file.
2. Ask Max to make a detached copy of HEAD~1 outside this repo and copy the new test into it. This skill creates nothing itself.
3. Max runs the test there. It must fail on the old code.
4. Max removes the copy. Record the red and green outputs.

Parents: plant-the-bug (watch tests go red) x juvenile-form (old versions in a detached worktree) x VERIFY

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
