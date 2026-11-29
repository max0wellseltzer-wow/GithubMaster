---
name: lean-claim-crucible
description: Use this whenever a saved-cost claim like lean-main "about 4k less per reply" sits beside a ratio claim like "15 of 15" in tv-lab errata and you want a check that can refute them.
---

# lean-claim-crucible

1. Quote both lines as the claims.
2. Run `awk '/[0-9]k/{print (/measured/?"measured":"UNMEASURED"),substr($0,1,50)}' brain/savings/savings.md; grep -o '[0-9]* of [0-9]*' tv-lab/errata.md | sort | uniq -c`.
3. Keep if every number is measured and ratios are full. Restrict if some ratios are partial. Discard if the 4k line prints UNMEASURED.
4. Grade S0 to S3. A null result is a full success. Report only.

Born from: crucible. Lens: Promptbreeder. Parents: errata-rerun-check, decision-menu.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
