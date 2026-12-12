---
name: graveyard-anchor-census
description: Checks whether GRAVEYARD.md entries can be cited by a stable anchor and how many markdown files cite it today. Use this whenever the graveyard is reorganized or an entry is referenced from another note.
---

# graveyard-anchor-census

1. Stable pagination helps only if something points at exact spots, so first count citations with `grep -rn "GRAVEYARD" --include=*.md . | wc -l`.
2. List entries with `grep -n -E "^(#|-|\|)" GRAVEYARD.md | cut -c1-90`. A line number alone is not a stable ID.
3. Count entries that carry a short id. If none do, report that references would break on reorder.
4. Report only. Propose ids in the answer, never in the file.

Born from: mechanism. Lens: Feynman's open problems. Parents: graveyard-entry-handicap, graveyard-evidence-split.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
