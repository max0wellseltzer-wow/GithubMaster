---
name: ledger-fate-vs-errata
description: Use this whenever a primordial-soup ledger count and a tv-lab note both claim progress, to follow their strongest pull to one count and label how each claim is known.
---

# ledger-fate-vs-errata

1. Count verdicts with `grep -o '"fate": [^,}]*' brain/ideas/2026-11-01_primordial-soup/ledger.jsonl | sort | uniq -c | sort -rn`.
2. Count corrections with `grep -ci errata tv-lab/progress.txt`.
3. Tag each number as perception (file read), inference, comparison or testimony (a note's say-so).
4. Stop after these two counts and one comparison sentence.

Born from: bounded-fascination. Lens: Nyaya pramanas. Parents: ledger-fate-by-track, soup-fate-assent-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
