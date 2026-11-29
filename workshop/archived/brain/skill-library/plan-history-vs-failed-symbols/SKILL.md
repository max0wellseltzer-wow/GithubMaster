---
name: plan-history-vs-failed-symbols
description: Follows the pull between the plan version index and the failed stock symbol list to one count. Use this whenever a later reader will inherit a dataset whose dropped items may be unrecorded.
---

# plan-history-vs-failed-symbols

1. State the pull. INDEX.md lists 49 plan files and data/stocks/FAILURES.txt lists symbols that returned no bars. The question is whether the plan history ever names that loss.
2. Run `cut -f3 data/stocks/FAILURES.txt | sort | uniq -c | sort -rn | head -5; grep -c -i -E 'FAILURES|delist|404' INDEX.md`.
3. Stopping point is those two outputs. If the second is 0, report that INDEX.md never names the loss. Open no other file.

Born from: bounded-fascination. Lens: Seventh generation (Haudenosaunee). Parents: cold-reader-round, archive-without-bloat.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
