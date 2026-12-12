---
name: errata-packet-census
description: Treats tv-ledger errata rows and shared packet lines as populations and counts died, survived and recombined with denominators. Use this whenever someone claims a ledger lineage was pruned or merged without a count.
---

# errata-packet-census

1. Run `grep -o '"DECISIONS.md":"[0-9a-f]*"' shared/packets.chain.jsonl | sort -u | wc -l` for distinct DECISIONS.md versions across the 87 packets.
2. Run `grep -c -i killed tv-ledger/errata.md` for died rows. Rows without it count as survived.
3. Count a packet as recombined only if its inputs hashes differ from the line before. Call the version count a proxy.
4. Report counts with denominators only.

Born from: evo. Lens: Zhuangzi's skilled butcher. Parents: riffle-check, ledger-missing-parent-rows.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
