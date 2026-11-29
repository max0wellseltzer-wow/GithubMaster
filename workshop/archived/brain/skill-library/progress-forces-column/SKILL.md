---
name: progress-forces-column
description: Use this whenever a D-numbered decision is added to tv-core/progress.txt, to find decisions that record a result but not the forces or rejected alternative.
---

# progress-forces-column

1. Run Select-String '\bD\d+\b' on tv-core/progress.txt and list gaps in numbering up to D191.
2. Flag each decision lacking because, instead of or rather than.
3. Group the rest by repeated resolution phrase and name any used three or more times as a pattern.
4. Print each pattern with its colliding forces, changing nothing.

Born from: negative-space. Lens: Alexander's pattern language. Parents: record-row-append, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
