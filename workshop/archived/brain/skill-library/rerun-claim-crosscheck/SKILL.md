---
name: rerun-claim-crosscheck
description: Pairs idea files that assume a single run with errata lines where a repeat run changed the result. Use this whenever an idea file proposes a script, fetch or ledger write that might be run twice.
---

# rerun-claim-crosscheck

1. Run `grep -n -i -E "re-?run|re-?point|twice|duplicate|retry|again" tv-ledger/errata.md` to list errata lines where a repeated run changed an outcome.
2. Run `grep -c -i -E "idempotent|re-?run|run again|retry" brain/ideas/*.md` and keep files with a nonzero count.
3. Pick one dated idea file that describes a procedure without saying what a second run does, and quote that line next to the closest errata line.
4. Print both quotes and say whether the errata confirms, refutes or is silent. Edit neither file.

Born from: counterweight. Lens: Idempotence. Parents: crispr-errata-immunity, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
