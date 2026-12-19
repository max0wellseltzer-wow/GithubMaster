---
name: surface-guard
description: Before and after any change to the ghm command, run the surface test (surfaceGHM.py) and show each changed snapshot for approval. Use when editing loadout/ghmGHM.py, CONTRACT.md or a door it calls.
---

# surface-guard

GHM is judged by what `ghm` prints. From {{GHM}}:

1. Before the edit: `python -B workshop/bench/surfaceGHM.py` - note what already fails (not yours).
2. After the edit: run it again. Exit 0: the surface held. Exit 1: it prints a short diff per case.
3. Show each diff and ask: is this change meant? Only after a yes:
   `python -B workshop/bench/surfaceGHM.py update <name>`, and the CONTRACT.md row for that command is updated too.
4. Unmeant diff: fix the code, never the snapshot.
End with the last surfaceGHM line, and `python -B workshop/bench/verifyGHM.py` (VERIFY OK).
