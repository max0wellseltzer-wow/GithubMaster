---
name: token-cut-clean-negatives
description: Use this whenever you need to test one token-cut candidate from brain/ideas/2026-10-29_token-cuts.md against one protection at a time, keeping negatives that show no change.
---

# token-cut-clean-negatives

1. Read the file (164 lines) and list each candidate cut with the protection it would remove.
2. Run `grep -n -i 'restart\|5 min\|%' brain/ideas/2026-10-29_token-cuts.md | head -20` to list lines stating conditions and percentages.
3. Pick one candidate, suspend one protection only, and note the conditions under which the cut holds.
4. Run it, record the result and keep negatives where the cost holds, then restore the protection.

Born from: register. Lens: Biomimicry. Parents: token-cuts-survival-ledger, token-cuts-niche-grid.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
