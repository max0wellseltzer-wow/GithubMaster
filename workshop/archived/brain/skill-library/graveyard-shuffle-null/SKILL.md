---
name: graveyard-shuffle-null
description: Use this whenever a graveyard entry's lesson might be generic, so it would read as true after the idea and cause of death are re-paired.
---

# graveyard-shuffle-null

1. Count entries and entries carrying numbers with `awk 'NF && !/^#/ {n++} /[0-9]/ {d++} END {print n, d}' GRAVEYARD.md`.
2. Pair each idea with a different entry's cause and lesson, using a fixed rotation by one.
3. Mark each shuffled pair as still true or broken.
4. A lesson that survives the shuffle is generic. Report that count against n. Edit nothing.

Born from: operation. Lens: Superforecasters' outside view. Parents: graveyard-number-census, graveyard-entry-handicap.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): the lesson column the file promises is absent from every row; became GT539 (HARVEST_2026-11-05.md).
