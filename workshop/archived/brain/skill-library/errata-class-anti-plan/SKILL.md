---
name: errata-class-anti-plan
description: Use this whenever you want tv-desk/errata.md turned into practice; it inverts each bracketed class into an anti-plan row, grades it EMBER, SEED or ASH, and gives each row a checker to rerun daily.
---

# errata-class-anti-plan

1. Run `grep -o "\[[A-Za-z_-]*\]" tv-desk/errata.md | sort | uniq -c | sort -rn` to list each class and its count.
2. Invert each class into a plan that would guarantee that mistake, one row each. Skip the header's own [class] tag.
3. Grade each row EMBER (still live), SEED (could become a check) or ASH (fixed, as the last line says it rewrote itself).
4. Write one grep checker per row and rerun one row per day.

Born from: register. Lens: Yoga darshana. Parents: supernova-seed-priors, failed-run-errata-match.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
