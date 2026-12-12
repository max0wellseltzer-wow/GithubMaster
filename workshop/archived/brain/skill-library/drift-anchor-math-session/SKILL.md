---
name: drift-anchor-math-session
description: Pin a mathematics session's goal to one object-level sentence and tag turns OBJECT or META. Use this whenever a long research session starts or seems to wander.
---

# drift-anchor-math-session

1. Run `python ../protocol-kit/scripts/pk.py anchor LOG "goal in one object-level sentence"`.
2. After each turn run `pk.py tag LOG OBJECT|META|MIXED "note"`.
3. Run `pk.py ledger LOG` when an alarm appears and show Max the counts.
4. Offer Max the choice to continue the meta work or return to the object, and do not redirect silently.

Parents: attention-residue (topics returning without a done word) x sequel-view (second-order consequences of steps) x DRIFT pin goal and tag turns

Status: Method using protocol-kit's commands; not yet tested on this project.
