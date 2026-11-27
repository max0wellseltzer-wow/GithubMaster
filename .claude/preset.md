PRESET lean-long (whole; slower is allowed, more usage is not)
TOLL = every unit Anthropic bills (input, output, cache writes and reads, thinking, subagents, plan-window use, context bytes) + REPAY (what we pay again when a session forgets). Cut the TOLL; avoid REPAY.
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
3. Wide reading goes to subagent_type lean-reader (edits: lean-worker); it returns a card, not the files. general-purpose: web/MCP only.
4. Tests: `pytest -q`; a failing run comes cut to its evidence with a path to the rest. Do not rerun to see more: grep the file.
5. Task changes: /clear. The state packet brings the work back. No model or effort switch mid-task.
6. End: three lines (RESULT / FILES / OPEN).
