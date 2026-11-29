---
name: handoff-verb-grid
description: Use this whenever you need to see which action types in brain/handoffs/2026-11-01_0256_db02b806.md have pending items and which have none, before picking the next task.
---

# handoff-verb-grid

1. Read the handoff (29 lines) and list each pending item with its action verb.
2. Run `grep -o -i 'rate\|paste\|decide\|check\|run' brain/handoffs/2026-11-01_0256_db02b806.md | sort -f | uniq -ci` from the repo root to count items per verb cell.
3. Mark each verb with zero items as an empty cell and list those as targets.
4. Keep the best-stated item per filled cell, marked reason-led if its outcome is checkable and imagination-led if not.

Born from: register. Lens: Ibn 'Arabi's two eyes. Parents: skill-maestro, handoff-imports-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
