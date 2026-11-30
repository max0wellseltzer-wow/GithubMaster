---
name: ledger-append-only-proof
description: Proves from git that skill-library/lineage-ledger/LINEAGE.jsonl has only been added to, never edited, so new notes can build on old ones. Use this whenever you add rows to the ledger.
---

# ledger-append-only-proof

1. Sum added and deleted lines over all commits with `git log --numstat --format=%h -- skill-library/lineage-ledger/LINEAGE.jsonl | awk 'NF==3{a+=$1;d+=$2} END{print a,d}'`.
2. A deleted sum of zero means every commit only added; otherwise list the commit sha with a non-zero deleted column.
3. Check that the row date field never decreases, with 402 rows on 2026-10-16 and 433 on 2026-11-01.
4. Keep the original row order, because position is the only record of sequence.

Born from: mechanism-card. Lens: pilot. Parents: skill-maestro, skill-retire.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
