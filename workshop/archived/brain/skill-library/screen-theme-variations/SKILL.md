---
name: screen-theme-variations
description: Use this whenever screens in data/forward/screen_picks.jsonl need inverted, stretched or overlapped variants drawn from their own where clauses.
---

# screen-theme-variations

1. `grep -o '"screen": "[a-z_]*", "where": "[^"]*"' data/forward/screen_picks.jsonl | sort | uniq -c` lists each screen and where pair.
2. For each pair write an inversion, a stretch of the rank cut, and an overlap on the same as_of.
3. Compare matches with stored per as_of.
4. Say which variant buds first and whether protocol copies live in C:\Autotrade\brain\ideas\2026-10-27_slop-protocols-for-the-brain.md. Report only.

Born from: wish. Lens: Bach's inventio. Parents: screen-promotion-vs-errata, screens-versus-errata-ratio.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
