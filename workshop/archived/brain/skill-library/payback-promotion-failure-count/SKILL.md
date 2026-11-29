---
name: payback-promotion-failure-count
description: Takes what the payback audit promoted or removed and counts the failed symbols that came with it, by reason, until every line is accounted for. Use this whenever an audit speaks of savings but a failures file may hold the unpaid part.
---

# payback-promotion-failure-count

1. Run `cut -f3 data/stocks/FAILURES.txt | sort | uniq -c | sort -rn | head -n 12` to count failures by reason.
2. Run `wc -l data/stocks/FAILURES.txt` and check the reason counts sum to it, so no line is left uncounted.
3. Run `grep -n -i -E 'fires|removed|promot' brain/ideas/2026-11-01_payback-audit.md | cut -c1-120` to list what the audit promoted.
4. Report which promotion left which reasons unpaid.

Born from: promotion-tax. Lens: Samkhya. Parents: payback-rerun-guard, rule-text-locator.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
