---
name: buyable-claim-vs-lab-dates
description: Compares the field names in the stock list with the dates the lab recorded. Use this whenever buyable.json is treated as current without a stated as-of date.
---

# buyable-claim-vs-lab-dates

1. State the silent assumption. data/stocks/buyable.json is read as current, though nothing says when.
2. Run `grep -o '"[A-Za-z_]*":' data/stocks/buyable.json | sort | uniq -c | sort -rn | head -15; grep -o '2026-[0-9-]*' tv-lab/progress.txt | sort -u`.
3. If no date-like key appears in the first list, the dated lab sessions cannot be matched to any row.
4. Print both outputs side by side and name what only the blend shows. Edit nothing.

Born from: counterweight. Lens: Conceptual blending. Parents: historian-eye, epoch-date-gap-probe.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
