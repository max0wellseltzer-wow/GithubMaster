---
name: lean-guide-read-vs-failed-tax
description: Splits the lean-study reading list into read, failed and cited-only items and checks the test file for coverage. Use this whenever a list is promoted as read and the unread part must be counted.
---

# lean-guide-read-vs-failed-tax

1. Run `grep -c 'HTTPError' brain/library/lean-study/GUIDE.md` to count failed fetches.
2. Run `grep -c -i 'lean' tv-tests/tests.json` to see what tests mention it.
3. Sort entries into three kinds, read, failed and cited only, each with its own properties, and report what the promotion left unpaid.

Born from: promotion-tax. Lens: Vaisheshika. Parents: promoted-phrase-tax-trace, lean-study-reread.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
