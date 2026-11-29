---
name: dated-counts-only-cage
description: Use this whenever lineage and tv-blend errata need comparing under a cage that allows only dates and counts. The banned obvious skill is matching errata IDs to skill names.
---

# dated-counts-only-cage

1. Run `grep -o '^- E[0-9]* \[[A-Z_]*\] 20[0-9-]*' tv-blend/errata.md | awk '{print $4}' | sort | uniq -c` for errata per day.
2. Run `grep -o '"date": "[^"]*"' skill-library/lineage-ledger/LINEAGE.jsonl | sort | uniq -c | tail -15` for lineage rows per day.
3. Write one table of both counts by date. Do not read prose or link entries to skills.
4. Say what a stranger would see, namely which days have one and not the other.

Born from: cagewright. Lens: Beginner's mind (Suzuki). Parents: errata-old-decision-ids, lineage-dates-lens-silence.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
