---
name: snapshots-rewrite-cost
description: Use this whenever you ask whether write amplification applies to tv-lens/data/snapshots.chain.jsonl. It says plainly where the idea is real and where it is only an analogy.
---

# snapshots-rewrite-cost

1. Run `grep -o '"bytes":[0-9]*' tv-lens/data/snapshots.chain.jsonl | cut -d: -f2 | awk '{s+=$1} END{print NR" snapshots, "s" payload bytes, "s/NR" mean"}'`.
2. Compare that total with the 9235 byte chain file. Each line is a pointer, so rewrites inside it do not occur.
3. Count distinct catalog_hash values. If one, the catalog is rewritten whole each time.
4. Give the verdict in two lines.

Born from: mechanism. Lens: Shannon's simplification. Parents: check-under-concurrent-writers, own-writes-guard.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
