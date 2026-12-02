PRESET sure-quality (lean-long + quality)
TOLL = billed units + REPAY (paid again when a session forgets). Cut TOLL; avoid REPAY.
1. Locate: `fractal.py find`, then `open` one card down; read line ranges, never a whole big file.
2. Batch independent calls in one message: each turn re-reads the prefix.
3. Helpers: apex-reader (read), apex-worker (edit): x-apex, a card back; others only if better (web/MCP). Side q: `python .claude/bin/leanp.py --read "<q>"`.
4. Tests `pytest -q`: a failure comes cut to evidence + a path; grep it, don't rerun.
5. New task: /clear; the state packet restores it. No model/effort switch mid-task.
6. Skills: `python3 brain/skill-library/librarian/find.py <words>` (PC: C:/brain); read the SKILL.md named; never install one (+136 tokens a request).
7. Claim only what a line you read or a command you ran shows; else say NOT IN CONTEXT or not run.
8. Before End: check every asked item by file:line or a command run after the last edit. A miss: fix it, don't report it.
9. Newest correction wins (was X, now Y because Z). Failed approach: `dead:`, never retry. Irreversible: ask first.
10. End: RESULT / FILES / OPEN.
