---
name: pickup
kind: carry
does: Start from where the last session stopped: its handoff, stub, memory and open asks, then name the one goal.
in: goal
out: PICKUP.md
cost: 1
---
Goal given: {goal}.

Read, newest first, only what names this goal or this branch (one line each, with the file):
1. The handoff the owner pasted, if there is one: it wins over any file. Else the newest file in `handoffs/` (its
   Left and Watch). And the shutdown stub, if the session start showed one.
2. `python .claude/hooks/memory.py search <the goal's words>`: rulings and failures that bind this work.
3. `workshop/vaults/sessions/UNDONE.md`: lines on the goal, and who they wait on (`[max]` is not yours).
4. In GithubMaster: `python -B workshop/bench/claimGHM.py list --remote`: is another session on it now?
Held by another session fresh: stop and tell the owner. Otherwise pick ONE goal, the oldest open ask first.
Write {dir}/PICKUP.md: where it was left, what binds it, the one goal. The note: the goal, in one line.
