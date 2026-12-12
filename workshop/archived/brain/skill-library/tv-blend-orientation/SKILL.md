---
name: tv-blend-orientation
description: Orients a newcomer to tv-blend and gives a test recipe, after checking that the sleep pass never reads it. Use this whenever tv-blend work starts cold.
---

# tv-blend-orientation

1. Run `grep -c tv-blend brain/_sleep/sources.txt; find tv-blend -maxdepth 1 | sort | head -20` to confirm the 0 mentions and see the layout.
2. Read the entry and readme files that find lists, and note the commands they name.
3. Find tests with `find tv-blend -name 'test*'` and write the recipe as one command per test file.
4. Propose, without applying, one line for sources.txt, and say what the recipe gives back.

Born from: empty-job. Lens: Honorable Harvest (Kimmerer). Parents: cold-replication, cold-reader-round.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
