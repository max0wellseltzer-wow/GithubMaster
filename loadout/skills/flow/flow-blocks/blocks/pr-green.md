---
name: pr-green
kind: do
does: Drive the PR that pr-sort marked fix to READY: merge the base in, fix the real red, push once.
in: prs.md, last
out:
cost: 3
---
Last step: {last}. Only when it says `fix`; otherwise `done --note "skipped: not fix"`.

GitHub Actions runs nothing (2026-12-31): red means the local gate. Merge the base branch in (never rebase or
force-push), run the gate here (`python -B workshop/bench/verifyGHM.py`, or the repo's `ship.py gate`): it records
the proof the merge queue and pre-push read. A real red one: the smallest fix, its test, the gate again, one push.
A red check on GitHub from another service: sort it first (`steward` skill: red on base, external, OS-only).
Then start `queue_status.py OWNER/REPO <PR> --merge` in the BACKGROUND (merge-queue: never wait by hand)
only when the owner asked for this work; otherwise mark it ready and leave the merge to them.
The note: what was red, what changed, and the PR's state now.
