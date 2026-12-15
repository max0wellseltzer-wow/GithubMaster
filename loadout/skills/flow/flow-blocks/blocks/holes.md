---
name: holes
kind: do
does: Attack one area for holes; prove each hole on a throwaway copy first, then fix it small.
in: goal
out: holes.md
cost: 4
---
Goal: {goal}. Area: the one named by `area=` in the step line, or the goal's.

1. Guess holes: odd paths, empty and huge input, a second run, a missing tool, a hostile machine.
2. Prove each one on a throwaway copy (a temp folder or repo) before touching the real one. Unproven is not a hole.
3. Fix each proven hole with the smallest change, and a test that failed before.
Write {dir}/holes.md: each hole, the command that proved it, the fix, lines +/-. Several areas can run in
parallel helpers, one area each (ten hole rounds were run this way, each proving before fixing).
