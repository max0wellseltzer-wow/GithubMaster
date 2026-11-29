---
name: ledger-honest-close
description: Closes a session ledger with counts for tags, alarms and kills, with nothing rounded in the session's favor. Use this whenever a session ends and a summary of its focus is requested.
---

# ledger-honest-close

1. Run `pk.py ledger LOG` and `pk.py tally LOG` where a kill log exists.
2. Copy the printed counts as printed.
3. Add one sentence on each alarm and what was chosen.
4. Do not add a rating of the session; the counts carry it.

Parents: session-roster (what ran and when) x paste-receipt (say exactly what arrived) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
