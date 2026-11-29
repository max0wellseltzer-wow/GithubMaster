---
name: lindy-skill-census
description: Ranks skills by how many maestro runs picked them and flags verdict rows with no cost sheet. Use this whenever a replacement of a long-used skill is proposed and its record in the ledger should be read first.
---

# lindy-skill-census

1. Run `grep -o '"skill": "[^"]*"' shared/skill-maestro/ledger.jsonl | sort | uniq -c | sort -rn | head`.
2. For the top three, read the first and last t values to get the span in days.
3. Match each verdict row's run id to a SHEET_COST row. List verdicts with no such row as claims without evidence.
4. State per skill the count and span the proposed replacement must beat. Do not edit the ledger.

Born from: register. Lens: Lindy. Parents: skill-maestro, ledger-belief-at-cutoff.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
