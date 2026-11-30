---
name: idea-verdict-hole
description: Counts verdict rows in the idea decisions file and checks for recorded cost, cap or revisit fields. Use this whenever a dropped idea might be cheap to keep and no downside limit was written down.
---

# idea-verdict-hole

1. Run `awk -F'|' '/DROP/{d++} /^\| [0-9]+ \|/{n++} END{print "rows",n+0,"drop",d+0}' brain/ideas/2026-11-02_idea-decisions.md`.
2. Run `grep -ciE 'cost|cap|budget|revisit' brain/ideas/2026-11-02_idea-decisions.md`. A low count shows rows carry a score and votes but no price of trying.
3. For each DROP, list the missing downside cap and a revisit date.
4. Report which drops have a small cap and a possible upside, and leave the file unchanged.

Born from: negative-space. Lens: Convexity. Parents: sunk-cost-check, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
