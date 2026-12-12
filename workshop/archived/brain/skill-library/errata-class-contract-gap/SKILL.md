---
name: errata-class-contract-gap
description: Use this whenever a tv-blend errata class may be missing from the generated contracts a later maintainer inherits. Counts one class, then stops.
---

# errata-class-contract-gap

1. Tally classes with `sed -n 's/^- E[0-9]* \[\([A-Z-]*\)\].*/\1/p' tv-blend/errata.md | sort | uniq -c | sort -rn`.
2. Take the top class and run grep -c for that word on CONTRACTS.md.
3. Report both numbers. Zero means a future reader cannot find the class from the contract.
4. Stop after that one class. Report only, edit nothing.

Born from: bounded-fascination. Lens: Seventh generation (Haudenosaunee). Parents: errata-class-prediction-lock, errata-owner-lineage-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
