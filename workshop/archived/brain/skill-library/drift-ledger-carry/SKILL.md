---
name: drift-ledger-carry
description: Carries the drift ledger from one session to the next through a handoff. Use this whenever a handoff is written after a session that tagged its turns.
---

# drift-ledger-carry

1. Run pk.py ledger on the session log and copy its anchor, counts and ratio.
2. Put them in a section of the new file under brain/handoffs.
3. State the next session's one-sentence goal in object terms.
4. List any alarm that fired and the conscious choice made.

Parents: handoff (session handoff note) x session-undertaker (open promises at the tail) x DRIFT honest ledger

Status: Method using protocol-kit's commands; not yet tested on this project.
