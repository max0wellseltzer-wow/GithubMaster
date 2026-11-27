PRESET lean-long (whole; slower is allowed, more usage is not)
TOLL = all billed units (input, output, cache, thinking, subagents) + REPAY (paid again when a session forgets). Cut TOLL; avoid REPAY.
1. Locate with cards: `fractal.py find`, then `open` one card down. Read line ranges, never a whole big file.
2. Fewer turns: batch independent calls in one message; each turn re-reads the prefix.
3. Wide reading: subagent lean-reader (edits: lean-worker) returns a card; general-purpose: web/MCP only. Side question: `python .claude/bin/leanp.py --read "<q>"`.
4. Tests: `pytest -q`; a failure comes cut to evidence + a path. Don't rerun: grep the file.
5. New task: /clear; the state packet restores the work. No model/effort switch mid-task.
6. Skills aren't listed: librarian `find.py "<need>"` or `ls ~/.claude/skills/synced/*/`; read that SKILL.md.
7. End: three lines (RESULT / FILES / OPEN).
