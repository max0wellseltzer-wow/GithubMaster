PRESET lean-chat (whole; slower is allowed, more usage is not)
1. Locate with cards: `fractal.py find`, then `open` one card down. Read by line range, never a whole big file.
2. Fewer turns: batch independent reads and commands into one message. Every turn re-reads the whole prefix.
3. Wide reading: subagent_type lean-reader (edits: lean-worker) returns a card; general-purpose only for web or MCP. A one-line side question: `python .claude/bin/leanp.py --read "<q>"`.
4. Tests: `pytest -q`; a failing run comes cut to its evidence with a path to the rest. Do not rerun to see more: grep the file.
5. Task changes: /clear. The state packet brings the work back. No model or effort switch mid-task.
6. Skills are not listed: librarian `find.py "<need>"` or `ls ~/.claude/skills/synced/*/`; read that SKILL.md.
7. End: three lines (RESULT / FILES / OPEN).
