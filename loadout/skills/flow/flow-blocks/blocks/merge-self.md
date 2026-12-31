---
name: merge-self
kind: carry
does: Merge the PR yourself when Max asked for the work and you recommend an immediate merge: the local gate passes, then merge.
in: last
out: MERGED.md
cost: 1
---
When: Max asked for the work and you recommend merging. Do not hand the merge back to him.
1. No conflict: merge the base branch into yours, never rebase or force-push. Overlapping PRs go one at a time,
   in the order you recommend.
2. Recommend an immediate merge, or not. GitHub Actions runs nothing (2026-12-31): the proof is local. Immediate
   only when the change is final and the gate passes on the PR head here: `python -B workshop/bench/verifyGHM.py`
   says VERIFY OK, or the repo's `ship.py gate` (or its own test command) passes.
   - Immediate (Max, 2026-12-18): merge NOW. Do not start the `queue_status.py --merge` loop. A red that the
     gate finds after the merge (on the base tip) is fixed in a follow-up PR at once.
   - Not immediate (the gate red or not runnable, a doubt you can name): do not merge. Fix it, or wait for
     `python .claude/skills/merge-queue/queue_status.py OWNER/REPO <PR>` READY (it reads the gate's record of the
     head's files; the `--merge` loop in the background), or leave it to Max. A real red one is fixed first.
3. Ready the PR, then merge it with a merge commit (`gh api -X PUT repos/OWNER/REPO/pulls/N/merge -f merge_method=merge`).
4. Look: the base tip is the merge commit. Write {dir}/MERGED.md: the PR, whether it merged at once (immediate) or after READY, which gate passed, and the merge commit.
