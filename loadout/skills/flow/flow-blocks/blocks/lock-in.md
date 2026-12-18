---
name: lock-in
kind: do
does: Turn a fixed failure into a check that would catch it again, and prove the check bites on the old code.
in: REPRO.md, last
out: LOCKED.md
cost: 2
---
Goal: {goal}. Last step: {last}.

A fix with nothing to stop its return is half a fix. Pick the narrowest home that runs without anyone asking:
- a case in the piece's own `--selftest` (most pieces here have one), or the repo's test file for it;
- a session's mistake (a command that should have been refused or asked): a line in `workshop/bench/incidents.txt`
  in its `want | where | tool | typed | what happened` form;
- a lesson no code can test: `python .claude/hooks/memory.py add failures "<title>" --body "..."`.
Prove it bites: undo the fix alone (`git stash push <the fixed file>`), run the check, see it fail, put the fix back
(`git stash pop`), see it pass. Write {dir}/LOCKED.md: the check, red on the old code, green now.
