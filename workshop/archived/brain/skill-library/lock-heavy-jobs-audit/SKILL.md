---
name: lock-heavy-jobs-audit
description: Use this whenever tv-screener/errata.md may name a heavy job that skips the shared lock, so A13 can say who must take it and what proves hook timeouts dropped.
---

# lock-heavy-jobs-audit

1. Run `grep -n -i -E 'lock|timeout|hook' tv-screener/errata.md | head -40`.
2. List each heavy job near a hit and mark whether it takes the lock.
3. State what must stay constant when jobs are reordered, one holder at a time.
4. Quote the entry proving a hook timeout dropped, or write "no proof found" (goal 81).

Born from: empty-job. Lens: Noether. Parents: long-job, quiet-window.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
