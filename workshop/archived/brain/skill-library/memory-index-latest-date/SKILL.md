---
name: memory-index-latest-date
description: Use this whenever you need to find what claude_components/memory/MEMORY.md has not recorded since its newest dated entry, measured against today's date.
---

# memory-index-latest-date

1. Read claude_components/memory/MEMORY.md (70 lines) and note each date it cites.
2. Run `grep -o '20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]' claude_components/memory/MEMORY.md | sort -u | tail -1` from the repo root to get the newest date it cites.
3. Count the days from that date to 2026-11-02, and name what Max decided after it that the index lacks.
4. Report the gap as the dated line the index lacks.

Born from: negative-space. Lens: Shannon's simplification. Parents: dead-lane-check, memory-index-free-riders.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
