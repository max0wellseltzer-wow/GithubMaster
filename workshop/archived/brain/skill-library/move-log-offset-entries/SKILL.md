---
name: move-log-offset-entries
description: Use this whenever you need each move into _me recorded in brain/_the-move/move-log.md matched to its source line, so no gain is booked without its offsetting entry.
---

# move-log-offset-entries

1. Read the log and list each move into _me.
2. Run `grep -n -- '->' brain/_the-move/move-log.md | tail -5` from the repo root to see the newest arrow records.
3. For each arrow, find its source on another line and mark any gain with none.
4. Run `grep -o -- '-> [^ ]*' brain/_the-move/move-log.md | sort | uniq -c | sort -rn | head -5`, where repeated destinations mark a chain.

Born from: register. Lens: Double-entry bookkeeping. Parents: two-log-date-strip, move-log-uncapped-moves.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
