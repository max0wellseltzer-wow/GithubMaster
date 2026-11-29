---
name: crossing-transfer-sort
description: Sorts rows of the colosseum results table into universal or specific by whether two count cells agree. Use this whenever results.md is regenerated.
---

# crossing-transfer-sort

1. Read the header first with `grep -m1 '^| ' brain/ideas/2026-10-31_prompt-colosseum/results.md`.
2. Count with `awk -F'|' '$3+0>0 {if ($3+0==$4+0) u++; else s++} END{print u+0, s+0}' brain/ideas/2026-10-31_prompt-colosseum/results.md`, universal then specific.
3. State which cells you assumed mean what. Do not call a row universal beyond what the header shows.
4. Report one label per row, edit nothing.

Born from: operation. Lens: Stoic assent. Parents: colosseum-regeneration-ledger, colosseum-zero-row-receipt-check.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
