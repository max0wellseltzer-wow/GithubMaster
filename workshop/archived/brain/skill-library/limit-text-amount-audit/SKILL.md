---
name: limit-text-amount-audit
description: Checks that each USD amount written as text in tv-exec/limits.toml matches its percent comment and signed reference. Use this whenever a limit figure is quoted or compared.
---

# limit-text-amount-audit

1. Print every quoted amount with `awk -F'"' '/= "/{print $2}' tv-exec/limits.toml`.
2. Divide max_total_loss 15000 by its 15% comment to get the implied start balance, then compare every other percent comment to that balance.
3. Confirm the header cites plans/PLAN.md §16.1 and DECISIONS.md D173, and report any limit line without a comment. Report only.

Born from: birth-by-use. Lens: Territory-based knowing. Parents: limit-headroom, exec-daybook.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
