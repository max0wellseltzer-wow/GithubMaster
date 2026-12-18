---
name: pr-sort
kind: decide
does: One open PR: land it, fix it, hold it for the owner, or close it, by what its checks and diff say.
in: inventory.md, last
out: prs.md
exits: land, fix, hold, close
cost: 1
---
Round {round}. The PR: the one `pick-next` just took ({last}).

1. `python .claude/skills/merge-queue/queue_status.py OWNER/REPO <PR>`: READY or why not (draft, red, conflict).
2. Read its description and the owner's last word on it. Is it still wanted? Does another PR or a base commit
   already carry it (`already-done` skill)?
- **land**: READY, wanted, and the owner asked for the work (the `merge-self` rule).
- **fix**: wanted, but red or conflicted for a reason this session can fix (the `steward` skill sorts red checks).
- **hold**: the owner must decide (`[max]` in UNDONE.md, a taste or money call): one question, with a default.
- **close**: superseded or moot; name what replaced it. Never close a PR this session did not open: hold it.
Append to {dir}/prs.md: the PR, the exit, the line that decided it.
