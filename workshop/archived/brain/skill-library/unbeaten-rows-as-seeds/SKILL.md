---
name: unbeaten-rows-as-seeds
description: Lists colosseum rows with games played and zero losses so small unbeaten records can be tested against stronger rivals. Use this whenever a results table has tiny samples that look perfect.
---

# unbeaten-rows-as-seeds

1. Run `head -n 8 brain/ideas/2026-10-31_prompt-colosseum/results.md` and name each column from the header before reading numbers.
2. Run `grep '^| ' brain/ideas/2026-10-31_prompt-colosseum/results.md | awk -F'|' '$3+0>0 && $5+0==0 {print $2, $3, $4}'` to print rows with plays and a zero in the fourth number.
3. For each unbeaten row note its sample size. A row like playoff_g2+sharp at 15 is a seed, not a result.
4. Propose one bracket where each seed meets the strongest rows. Zero unbeaten rows is a valid finding.

Born from: free-play. Lens: Mustard seed (Matthew 13). Parents: colosseum-zero-row-receipt-check, chess-ladder.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
