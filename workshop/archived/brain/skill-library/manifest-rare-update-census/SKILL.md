---
name: manifest-rare-update-census
description: Counts the rarest update kinds in the stock MANIFEST and checks them against the forked packet chain. Use this whenever an odd event needs an owner before any Market Fire claim.
---

# manifest-rare-update-census

1. Run `grep -o '"update": "[A-Z_]*"' data/stocks/MANIFEST.jsonl | sort | uniq -c | sort -n | head -5` to list the rarest update kinds.
2. Run `grep -c '"seq"' plans/from_cloud_branches/intelligent-gates_packets_chain_fork_2026-10-10.jsonl.txt` and compare it with the 6 entries its header claims.
3. For each rare kind, note the process that wrote it and its "why" field. Report only.

Born from: market-fire. Lens: Novelty search. Parents: manifest-update-assumption, errata-packet-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
