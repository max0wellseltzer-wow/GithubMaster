---
name: bar-label-open-versus-close-check
description: Determines whether each source labels a bar by its open or its close time, by aligning to a known event. Use this whenever two sources are joined by timestamp.
---

# bar-label-open-versus-close-check

1. Pick a bar with an extreme known time such as a scheduled-event spike from the MT5 calendar tape.
2. Find where the spike lands in each source's timestamps.
3. If the offsets differ by exactly one bar width, label conventions differ.
4. Print the offset and which loader assumes which label.

Parents: indicator-parity (bar by bar alignment) x crossmatch (best time match) x VERIFY-cheapest-falsifier-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.
