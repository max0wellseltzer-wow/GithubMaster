---
name: repair-seam-lines
description: Use this whenever tv-forge/errata.md needs its repairs of earlier repairs made visible. The obvious skill, matching errata to claude_components/memory/MEMORY.md lessons, is banned, so this reads errata alone.
---

# repair-seam-lines

1. Run `grep -n -i -E "again|regress|retry|re-fix|recur|reopen" tv-forge/errata.md | cut -c1-100 | head -n 20`.
2. Treat each hit as a seam. Report its line number and CLASS tag, with no memory file lookup.
3. Compare the hit count with the 220 line total and say which seams sit near the end.
4. Report only, never change the log.

Born from: cagewright. Lens: Kintsugi. Parents: skill-maestro, failed-run-errata-match.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
