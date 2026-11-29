---
name: primordial-fate-sibling
description: Use this whenever primordial soup ledger records need their fate values compared record by record, so content unique to one record can be carried over to a sibling record.
---

# primordial-fate-sibling

1. Run `grep -o '"fate": "[^"]*"' brain/ideas/2026-11-01_primordial-soup/ledger.jsonl | sort | uniq -c | sort -rn` to count each fate value across the records.
2. Pair each record with an unusual fate with a sibling record that shares its wave number, and compare the two.
3. List only content present in one sibling and absent from the other, for a person to review.
4. Invert the fate of each listed item, stretch it across one more wave, and report the result without changing the ledger.

Born from: register. Lens: Bach's inventio. Parents: ledger-fate-vs-errata, ledger-fate-by-track.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
