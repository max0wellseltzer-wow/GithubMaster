---
name: progress-claim-words
description: Use this whenever tv-harvest/progress.txt is read as status, to count completion words per session line so the reader discounts them before looking.
---

# progress-claim-words

1. Run `awk '{n=gsub(/built|fixed|passes|passed|tests/,"&"); print NR, n, length($0)}' tv-harvest/progress.txt`.
2. Read the highest-count line last, not first.
3. For each claim, write what observation would show it, such as a test run, a file listing or a query output.
4. Report claims naming no such observation. Do not edit.

Born from: free-play. Lens: Rumi's polishing. Parents: forward-line-length-first, forgetting-claim-vs-guard-log.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
