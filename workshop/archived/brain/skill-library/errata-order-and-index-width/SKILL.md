---
name: errata-order-and-index-width
description: Tests the errata claim newest last and the index claim of ten columns. Use this whenever either file is cited as ordered or well formed.
---

# errata-order-and-index-width

1. Claim A is "# Errata (append-only; newest last)". Run `grep -oE '20[0-9]{2}-[0-9]{2}-[0-9]{2}' tv-core/errata.md | awk 'p>$0{n++} {p=$0} END{print n+0}'`; above 0 restricts it.
2. Claim B is the header of plans/from_conversations/_index.csv. Run `awk -F, 'NR>1 && NF!=10' plans/from_conversations/_index.csv | wc -l`; above 0 means heading commas break it.
3. Grade S0 to S3 per harnesses/audit/crucible.md. Zero keeps, a few restricts, many discards, and a null result is a full success.

Born from: crucible. Lens: Bach's inventio. Parents: claim-status-labels, errata-index-shape-first.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
