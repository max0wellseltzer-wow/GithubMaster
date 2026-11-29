---
name: forward-line-length-first
description: Use this whenever you open tv-forward/progress.txt, since 23 lines hold 14052 bytes and the fat lines may carry claims from a branch that never landed. Look at line sizes before reading for meaning.
---

# forward-line-length-first

1. Run Get-Content tv-forward/progress.txt | ForEach-Object { $_.Length } and print a text bar per line with its number.
2. Mark lines longer than twice the median as dense.
3. In dense lines, pull out branch names and the words "not landed", such as the claude/screener-inspirations-2026-10-10 entry.
4. List which claims exist only on unlanded branches, then report in chat without editing the file.

Born from: birth-by-use. Lens: Tukey. Parents: skill-maestro, branch-harvester.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
