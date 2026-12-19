---
name: fence
kind: check
does: Fix the goal and its done-test in one line, then run the test now and see it fail.
in: goal, last
out: FENCE.md
cost: 1
---
Goal: {goal}. Last step: {last}.

1. One line: `goal: <the goal> | done: <one command>`. The command must say done by itself (exit 0, a line such as
   `VERIFY OK`, a selftest's `ok`), never "looks right". No command fits? Ask the owner for one; do not guess.
2. Run the command now. RED is the start you want. Already green: the goal is done, or the test cannot see it;
   say which, and sharpen the test until it is red on today's code.
Write {dir}/FENCE.md: the goal line, the command, its output now (last 5 lines). Send the goal line once as a
message, so the goal.line kit keeps it past a compaction. The note: the command and RED or why not.
