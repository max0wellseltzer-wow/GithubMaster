---
name: library-repair-closure
description: Use this whenever you want to know which failing fetches in brain/library/harvest.log the library could repair itself and which need an outside fix, written as colliding forces and the arrangement that settles them.
---

# library-repair-closure

1. Run Select-String on brain/library/harvest.log for "^\[" to list sections, ignoring the byte order mark on line one.
2. Under each section count lines containing HTTPError, Forbidden or timeout, and name the site or fetcher behind them.
3. Mark a failure self-repairable only if a retry from catalog.jsonl entries could fix it. Otherwise add it to an external fixes list.
4. For each repeated failure, write the two forces in conflict and the recurring arrangement. Report in chat only.

Born from: outside. Lens: Alexander's pattern language. Parents: skill-maestro, harvest-log-coverage-gap.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
