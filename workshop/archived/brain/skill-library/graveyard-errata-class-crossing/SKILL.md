---
name: graveyard-errata-class-crossing
description: Use this whenever a GRAVEYARD.md cause and a tv-blend errata class might be the same failure, to test whether the overlap is real.
---

# graveyard-errata-class-crossing

1. Quote one GRAVEYARD.md line with numbers and one errata entry such as E15 as the two claims.
2. Count classes with `grep -o '^- E[0-9]* \[[A-Z-]*\]' tv-blend/errata.md | awk '{print $3}' | sort | uniq -c`.
3. Grep GRAVEYARD.md for each class word. A class recurring as a cause keeps the claim, wording-only overlap restricts it, none discards it.
4. Grade S0 to S3. A null result is a full success.

Born from: crucible. Lens: Conceptual blending. Parents: errata-link-pass, errata-class-contract-gap.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
