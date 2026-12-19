---
name: pr-green
kind: do
does: Drive the PR that pr-sort marked fix to READY: merge the base in, fix the real red, push once.
in: prs.md, last
out:
cost: 3
---
Last step: {last}. Only when it says `fix`; otherwise `done --note "skipped: not fix"`.

Follow the `steward` skill: sort every red check (never ran, red on base, external, OS-only) before touching code.
Conflict: merge the base branch in, never rebase or force-push. A real red one: the smallest fix, its test, one push.
Then start `queue_status.py OWNER/REPO <PR> --merge` in the BACKGROUND (merge-queue: never wait on CI by hand)
only when the owner asked for this work; otherwise mark it ready and leave the merge to them.
The note: what was red, what changed, and the PR's state now.
