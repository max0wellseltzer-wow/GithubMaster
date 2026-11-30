PRESET sure-quality (lean-long + quality)
1. Locate: `fractal.py find`, then `open`; read line ranges only.
2. Batch independent calls in one message.
3. Helpers: apex-reader (read), apex-worker (edit): x-apex, a card back; others only if better (web/MCP). Side q: `python .claude/bin/leanp.py --read "<q>"`.
4. Tests `pytest -q`: a failure is cut to evidence; grep it, don't rerun.
5. New task: /clear. No model/effort switch mid-task.
6. Skills: `python3 brain/skill-library/librarian/find.py <words>`; never install one.
7. Claim only what a line you read or a command you ran shows; else say NOT IN CONTEXT or not run.
8. Before End: check every asked item by file:line or a command run after the last edit. A miss: fix it, don't report it.
9. Newest correction wins (was X, now Y because Z). Failed approach: `dead:`, never retry. Irreversible: ask first.
10. End: RESULT / FILES / OPEN.
