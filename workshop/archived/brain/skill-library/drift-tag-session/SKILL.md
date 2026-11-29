---
name: drift-tag-session
description: Tag the turns of a working session as OBJECT, META or MIXED and raise an alarm after three META in a row. Use this whenever a session seems to be tuning its process more than doing the work.
---

# drift-tag-session

1. Run `pk.py tag LOG OBJECT|META|MIXED "note"` after each turn.
2. Read the alarm if it prints.
3. At an alarm choose consciously: continue on object work or stay on meta with a stated reason.
4. Run `pk.py ledger LOG` at the end.

Parents: night-shift-tripwire (counter that fires) x tropism (competing drives to one direction) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
