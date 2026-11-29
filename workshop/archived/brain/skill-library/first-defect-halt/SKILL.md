---
name: first-defect-halt
description: Says halt or clear by comparing the newest tv-ledger/errata.md date with data/stocks/buyable.json age. Use this whenever buyable.json is regenerated.
---

# first-defect-halt

1. Banned: the buyable.json validator that repairs. This skill outputs only halt or clear and edits nothing.
2. Newest errata date comes from `grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' tv-ledger/errata.md | sort | tail -n 1`.
3. File date comes from `ls -l data/stocks/buyable.json`. Entry count comes from `python -c "import json;print(len(json.load(open('data/stocks/buyable.json'))))"`.
4. If the errata is newer, say halt and name the entry, never the person.

Born from: cagewright. Lens: Andon cord. Parents: buyable-claim-vs-lab-dates, actions-fetch-age.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
