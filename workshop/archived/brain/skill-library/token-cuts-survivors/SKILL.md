---
name: token-cuts-survivors
description: Strips each percentage claim in the token cuts note of the cases it does not hold in, and keeps what remains. Use this whenever a token saving figure is about to be quoted or acted on.
---

# token-cuts-survivors

1. Count the figures with `grep -o -E '[0-9]+(-[0-9]+)?%' brain/ideas/2026-10-29_token-cuts.md | sort | uniq -c | sort -rn | head -15`.
2. For each figure, find its line with grep -n and write what it is not: not measured, not independent of restarts, not a range.
3. Cross out every figure that fails one exclusion.
4. Report the figures that survive all exclusions, with line numbers. Do not edit the note.

Born from: free-play. Lens: Neti neti (Vedanta). Parents: token-claim-measured-ratio, unmeasured-claim-sorter.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
