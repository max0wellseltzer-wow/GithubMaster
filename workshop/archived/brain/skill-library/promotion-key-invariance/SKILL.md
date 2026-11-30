---
name: promotion-key-invariance
description: Use this whenever a record is promoted into data/stocks/universe.json, to show what must stay constant and what tv-harvest left unpaid.
---

# promotion-key-invariance

1. Run `grep -o '"[a-z_]*":' data/stocks/universe.json | sort | uniq -c | sort -rn | head -12` to see real keys and counts.
2. Pick the key that marks promotion. Reordering the file must leave these counts unchanged.
3. Run `grep -n -i -E 'promot|not yet|todo|later' tv-harvest/progress.txt | head` for debts.
4. Report counts and debts. Edit neither file.

Born from: promotion-tax. Lens: Noether. Parents: universe-rare-key-sheep, promoted-phrase-tax-trace.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
