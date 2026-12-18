---
name: merge-self
kind: carry
does: Merge the PR yourself when Max asked for the work and you recommend an immediate merge: Claude's check, then merge before CI.
in: last
out: MERGED.md
cost: 1
---
When: Max asked for the work and you recommend merging. Do not hand the merge back to him.
1. No conflict: merge the base branch into yours, never rebase or force-push. Overlapping PRs go one at a time,
   in the order you recommend.
2. Recommend an immediate merge, or not. Immediate only when the change is final and Claude's check passes
   on the PR head: `python -B workshop/bench/verifyGHM.py` says VERIFY OK, or the repo's own test command passes.
   - Immediate (Max, 2026-12-18): merge NOW, before CI's checks finish. Do not wait on CI, do not start the
     `queue_status.py --merge` loop. A CI red that lands after the merge is fixed in a follow-up PR at once.
   - Not immediate (Claude's check red or not runnable, a doubt you can name): do not merge before CI. Wait for
     `python .claude/skills/merge-queue/queue_status.py OWNER/REPO <PR>` READY (the `--merge` loop in the
     background), or leave it to Max. A red one that is not the PR's own fault, shown by a line you read, does
     not block. A real red one is fixed first.
3. Ready the PR, then merge it with a merge commit (`gh api -X PUT repos/OWNER/REPO/pulls/N/merge -f merge_method=merge`).
4. Look: the base tip is the merge commit. Write {dir}/MERGED.md: the PR, whether it merged before CI (immediate) or after READY, which check passed, and the merge commit.
