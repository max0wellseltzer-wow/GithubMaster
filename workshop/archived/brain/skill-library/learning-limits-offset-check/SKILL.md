---
name: learning-limits-offset-check
description: Use this whenever a take-away in skill-library/skill-maestro/references/LEARNING_LIMITS_2026-10-22.md claims a gain and you need the cost that balances it.
---

# learning-limits-offset-check

1. Read the file (63 lines) and list each item it says we have learned or can learn.
2. Run `grep -n -i "can't\|will not\|user's word" skill-library/skill-maestro/references/LEARNING_LIMITS_2026-10-22.md` from the repo root to list its limit lines.
3. Pair each learned item with the limit line that books its cost; an unpaired item stays open.
4. Treat removing code as the one real decision here, and report that its approval rests on the user's word.

Born from: fascination. Lens: Double-entry bookkeeping. Parents: skill-maestro, learning-limits-leverage-prereg.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
