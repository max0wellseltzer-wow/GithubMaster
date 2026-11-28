---
name: decision-line-weight-report
description: Use this whenever DECISIONS.md must be read for a task, because 145359 bytes in 202 lines means entries average over 700 bytes and a few dominate.
---

# decision-line-weight-report

1. Run Get-Content DECISIONS.md | ForEach-Object { $_.Length } with line numbers and sort descending.
2. List the ten heaviest entries by id and their share of the total bytes.
3. For each, search later ids for the word supersedes and mark it superseded or live.
4. Report the single superseded entry whose omission from a reading set saves the most bytes. Never edit the append-only file.

Born from: birth-by-use. Lens: Taleb's via negativa. Parents: forward-line-length-first, file-digest-cards.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
