---
name: no-bloat
kind: do
does: Weigh the diff's size against its value and remove what the change did not need.
in: goal
out:
cost: 2
---
Goal: {goal}.

Read the whole diff (`git diff --stat`, then the diff). For each new file, option, flag, line of docs: did the goal
need it? Remove what it did not. Prefer one more line in an existing file to a new file.
The note you pass to `done`: lines added and removed before and after, and what was taken out.
