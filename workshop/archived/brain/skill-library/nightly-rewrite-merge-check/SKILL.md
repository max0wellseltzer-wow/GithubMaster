---
name: nightly-rewrite-merge-check
description: Use this whenever parallel sessions might share data/nightly/nightly_console.log style records, to test if they are grow-only sets or if rewrites break conflict-free merging.
---

# nightly-rewrite-merge-check

1. Run `awk '/REWRITTEN/{t++} /.REWRITTEN.: [1-9]/{r++} END{print r" of "t" batches rewrote rows"}' data/nightly/nightly_console.log`.
2. A nonzero first number means rows change in place, so a union merge would lose or conflict. Say so.
3. If it is zero, say the log is append-only in these lines and the mechanism fits.
4. Report only. Change no log.

Born from: mechanism. Lens: Clonal selection. Parents: nightly-log-quote-ledger, console-log-missing-clock.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
