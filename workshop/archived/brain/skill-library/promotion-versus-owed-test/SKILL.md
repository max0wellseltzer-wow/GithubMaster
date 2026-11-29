---
name: promotion-versus-owed-test
description: Use this whenever a decision in tv-guard/progress.txt is promoted to a rule, to see what the mess note says that promotion left unpaid.
---

# promotion-versus-owed-test

1. Print recent decisions and the owed count with `grep -o 'D[0-9][0-9]*' tv-guard/progress.txt | tail -3; grep -ci 'owed\|cannot tell' brain/ideas/2026-11-01_what-caused-the-mess.md`.
2. Sort every item into one kind only, decision, test owed or correction, and list its date, evidence and owner.
3. For D191, fuzz following the lock to place_real_order, state which mess-note claim it never tested.
4. Report unpaid items. Change nothing.

Born from: promotion-tax. Lens: Vaisheshika. Parents: promoted-phrase-tax-trace, progress-forces-column.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
