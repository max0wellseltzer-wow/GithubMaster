---
name: token-claim-measured-ratio
description: Follows percent claims in the token-cuts note to one count, how many carry the word measured, set beside the guard errata count. Use this whenever a token saving is quoted as settled.
---

# token-claim-measured-ratio

1. Count measured percent lines with `grep '%' brain/ideas/2026-10-29_token-cuts.md | grep -ci measured`.
2. Count all percent lines with `grep -c '%' brain/ideas/2026-10-29_token-cuts.md` and errata entries with `grep -c '^- E' tv-guard/errata.md`.
3. Stop there. E5 is tagged TRUST, so list only percent lines lacking measured and read nothing further.

Born from: bounded-fascination. Lens: Shannon's simplification. Parents: crispr-errata-immunity, token-board-reconcile.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
