---
name: cadence-evidence-census
description: Counts cadence definitions against completion records in shared/cadence.chain.jsonl, then asks which tv-guard errata a missed cadence would have caught. Use this whenever a cadence is assumed to be running.
---

# cadence-evidence-census

1. Obvious skill, banned here. Recompute the hash chain and prev links.
2. Cage. Use only the keys evidence and period_days, never hashes. Run `grep -o -E '"(evidence|period_days)"' shared/cadence.chain.jsonl | sort | uniq -c`.
3. Premortem. Assume each [TRUST] entry in tv-guard/errata.md recurred unnoticed. Name the cadence that would have caught it, or "none".
4. Report the none rows.

Born from: cagewright. Lens: Klein's premortem. Parents: chain-fork-guard, shared-ground-errata-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
