---
name: guard-log-open-lines
description: Lists lines in tv-guard/progress.txt that are bare decision tags or name place_real_order instead of a session. Use this whenever the guard's unfinished edge needs reading.
---

# guard-log-open-lines

1. The surprise is that the last line is a bare decision tag, D191, not a session entry.
2. Run `grep -n "^D[0-9]\|place_real_order" tv-guard/progress.txt | cut -c1-140`.
3. Report each hit by line number as left open, and note what a finished entry would lose. Propose no closing edit.

Born from: birth-by-use. Lens: Wabi-sabi. Parents: riffle-check, unfinished-edge-reread.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
