---
name: colosseum-zero-row-receipt-check
description: Counts results rows that end in zero and checks whether the file records when and how much ran. Use this whenever a generated results table reports success by showing nothing, so the reader can tell a clean zero from a run that never happened.
---

# colosseum-zero-row-receipt-check

1. Run `awk -F'|' 'NF>=5 && $3+0>0 && $5+0==0 {n++} END {print n+0, "rows close on a zero"}' brain/ideas/2026-10-31_prompt-colosseum/results.md` to count zero-ending rows with a nonzero total.
2. Run `grep -c -E '20[0-9][0-9]-[0-9][0-9]|UTC|utc' brain/ideas/2026-10-31_prompt-colosseum/results.md` to see whether any run time is recorded.
3. If the count is 0, report that a zero here cannot be told from a skipped run, and name who needs the missing line. Edit nothing.

Born from: operation. Lens: Meadows on information flows. Parents: module-rent, receipt-report.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
