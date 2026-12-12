---
name: honest-ledger-closeout
description: End a long job with a ledger of what was tried, killed, found and left open, with counts. Use this whenever a job closes and the reply would otherwise show only the wins.
---

# honest-ledger-closeout

1. Run `pk.py tally LOG` if a kill log exists, else build one from notes.
2. Count claims tried, killed, found, open.
3. List the killed ones with the reason in a few words.
4. Print kills per find as the yield and say what check would raise it next.

Parents: sandpile (many small events add up) x lot-acceptance (counts of claims checked) x HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.
