---
name: errata-class-counterparty
description: Names the party forced to act in tv-forge/errata.md and what its records show, then asks what the pilot result leaves out. Use this whenever a pilot pass needs checking against mistakes already filed. Research only.
---

# errata-class-counterparty

1. The forced party is the append-only errata writer, who must file every mistake under a CLASS.
2. Run `grep -o '\[[A-Z-]*\]' tv-forge/errata.md | sort | uniq -c | sort -rn | head -12`.
3. Read the passing names in brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md and count how many aim at the top class.
4. Write the one question the counts raise, such as which class has no pilot at all. Report only.

Born from: market-fire. Lens: Leonardo's saper vedere. Parents: forced-party-process-trace, forgery-plan.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
