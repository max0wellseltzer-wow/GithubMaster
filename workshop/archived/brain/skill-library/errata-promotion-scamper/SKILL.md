---
name: errata-promotion-scamper
description: Use this whenever an errata fix in tv-blend becomes a required rule. It counts errata classes, checks which brain/ideas notes mention the fix, and runs substitute, combine, reverse and remove on each promoted fix.
---

# errata-promotion-scamper

1. Run `grep -o -E "^- E[0-9]+ \[[A-Z_]+\]" tv-blend/errata.md | cut -d' ' -f3 | sort | uniq -c | sort -rn` for the class counts.
2. Run `grep -s -c -E "errata|TryTok" brain/ideas/*.md` to see which idea notes mention the errata or the E15 fix.
3. For each fix that became a required argument, such as E15's TryTok, apply substitute, combine, reverse and remove, and write what each breaks.
4. List notes with a zero count as unpaid cost. Report only; edit nothing.

Born from: promotion-tax. Lens: SCAMPER. Parents: screen-promotion-vs-errata, crispr-errata-immunity.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
