---
name: chain-seq-gap-count
description: Use this whenever you must show that every record in tv-lens/data/snapshots.chain.jsonl is accounted for with no seq gap, and which snapshot is the odd one by size.
---

# chain-seq-gap-count

1. Run `grep -o '"seq":[0-9]*' tv-lens/data/snapshots.chain.jsonl | cut -d: -f2 | sort -n | awk 'NR>1&&$1!=p+1{print "gap after",p} {p=$1} END{print NR" records, last seq "p}'`.
2. Run `grep -o '"bytes":[0-9]*' tv-lens/data/snapshots.chain.jsonl | cut -d: -f2 | sort -n | sed -n '1p;$p'` for the smallest and largest snapshot.
3. Read C:\Autotrade\plans\MAX_CARD_SCAN_NOTHING_FORGOTTEN_2026-10-31.md and list which items this chain cannot show.
4. Report the extreme-size record as the unseen behavior.

Born from: wish. Lens: Novelty search. Parents: backup-witness, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
