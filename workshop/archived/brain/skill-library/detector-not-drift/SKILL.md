---
name: detector-not-drift
description: Make sure the tool that watches drift does not itself consume the session. Use this whenever drift tagging takes more turns than the work.
---

# detector-not-drift

1. Run `pk.py ledger LOG` and count tag lines.
2. Compare to OBJECT turns.
3. If tagging exceeds a quarter of turns, tag only at step ends.
4. Record the change in the ledger as a choice.

Parents: module-rent (cost per catch) x vestigial (unused structure) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
