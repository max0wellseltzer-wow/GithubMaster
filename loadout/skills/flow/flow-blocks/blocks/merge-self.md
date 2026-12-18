---
name: merge-self
kind: carry
does: Merge the PR yourself when Max asked for the work and you recommend it, after one passing check (Claude's or CI's).
in: last
out: MERGED.md
cost: 1
---
When: Max asked for the work and you recommend merging. Do not hand the merge back to him.
1. No conflict: merge the base branch into yours, never rebase or force-push. Overlapping PRs go one at a time,
   in the order you recommend.
2. One check passes on the PR head, and either can stand in for the other:
   - Claude's: `python -B workshop/bench/verifyGHM.py` says VERIFY OK, or the repo's own test command passes;
   - CI's: every check run succeeded (`python .claude/skills/merge-queue/queue_status.py OWNER/REPO <PR>` says READY).
   A red one that is not the PR's own fault, shown by a line you read, does not block. A real red one is fixed first.
3. Ready the PR, then merge it with a merge commit (`gh api -X PUT repos/OWNER/REPO/pulls/N/merge -f merge_method=merge`).
4. Look: the base tip is the merge commit. Write {dir}/MERGED.md: the PR, which check passed, and the merge commit.
