---
name: colosseum-regeneration-ledger
description: Use this whenever prompt-colosseum results need turning into pairings that cap the population and keep every losing view on record.
---

# colosseum-regeneration-ledger

1. Run `awk -F'|' '$2 ~ /\+/ {print $2,$3,$4,$5}' brain/ideas/2026-10-31_prompt-colosseum/results.md | head -20` to list composed entrants.
2. Cap the set at 8 composites. Keep one only if both parts also appear alone as rows.
3. For each part that lost, write one line on what it protected, quoted from its row.
4. Print the lines for Max. Do not edit results.md.

Born from: outside. Lens: Eilu v'eilu. Parents: lineage-ledger, colosseum-zero-row-receipt-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
