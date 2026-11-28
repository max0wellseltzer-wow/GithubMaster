---
name: lawful-route-tradeoffs
description: Use this whenever you need the open tensions in the tv-lens progress log, with each lawful route cost set against the D-number that settles it.
---

# lawful-route-tradeoffs

1. Run `grep -n -i "lawful\|non negotiable" tv-lens/progress.txt | cut -c1-200` to list lines where the lawful route is set against live chart access.
2. For each line, write one pair: what improves (auditable record) and what worsens (speed or live feed).
3. Report pairs with no closing D-number first, then the M-series items on the same lines, using `grep -o "M[0-9]\+" tv-lens/progress.txt | sort | uniq -c`. Edit nothing.

Born from: wish. Lens: TRIZ. Parents: catalog-license-to-lawful-route-ledger, guard-log-open-lines.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
