---
name: cleanup
kind: do
does: Stop this session's background jobs, remove what it generated and should not keep, leave the gate green.
in: goal
out:
cost: 1
---
Goal: {goal}.

1. Stop only the background jobs this session started, by their id. Leave every other process alone.
2. Remove what this session made and should not keep: __pycache__ from runs without -B, temp folders, scratch
   copies. `git status --short` shows what is new; touch only what you know you made.
3. Run the repo's gate (in GithubMaster: `python -B workshop/bench/verifyGHM.py`) and see it green.
The note you pass to `done`: what was stopped, what was removed, the gate's last line.
