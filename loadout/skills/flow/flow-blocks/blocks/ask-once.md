---
name: ask-once
kind: carry
does: Collect every approval the plan needs into one question set, ask once, then run unattended.
in: goal
out: asks.md
cost: 1
---
Goal: {goal}.

Walk the whole flow ahead (`flow.py run <flow> --dry` shows it). List every point that would stop for the owner:
spending money, pushing, merging, deleting, installing, writing outside the repo, a choice only they can make.
Ask them all in one message, each yes/no or a short pick, with the default you will use.
Write {dir}/asks.md: each ask and its answer. From here on, do not stop to ask; what was not approved is skipped.
