---
name: lineage-pin-check
description: Tests whether every tv-lens errata entry carries a class and whether the Primordial Soup handoff pins a content hash. Use this whenever either is cited as a review record.
---

# lineage-pin-check

1. Claim A is the header phrase "each carries a [CLASS]". Run `grep '^- E' tv-lens/errata.md | grep -vcE '^- E[0-9]+ \[[A-Z_]+\]'`; above 0 restricts it.
2. Claim B is the title "# Handoff: Primordial Soup skills plan (session db02b806)". Run `grep -oE '\b[0-9a-f]{7,40}\b' brain/handoffs/2026-11-01_0256_db02b806.md | grep '[0-9]' | grep -vc db02b806`; 0 restricts it to named by session only.
3. Grade S0 to S3 per harnesses/audit/crucible.md. A null result is a full success.

Born from: crucible. Lens: Git and Merkle trees. Parents: primordial-soup-other-side, errata-owner-lineage-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
