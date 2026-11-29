---
name: crucible-errata-colosseum-check
description: Use this whenever you need a crucible check of two claims, one from tv-harvest/errata.md and one from the colosseum results, where a null result counts as full success and each claim is graded S0 to S3.
---

# crucible-errata-colosseum-check

1. Quote the last line of tv-harvest/errata.md, which ends with "(7 of 7 killed)." as the claim.
2. Check it: `grep -o '[0-9]* of [0-9]* killed' tv-harvest/errata.md | awk '$1!=$3'` prints any count that is not a full kill.
3. Quote the row "| playoff_g2+sharp | 15 | 15 | 0 |" from brain/ideas/2026-10-31_prompt-colosseum/results.md as the claim, then check it: `awk -F'|' 'NF>4 && $3+0!=$4+0' brain/ideas/2026-10-31_prompt-colosseum/results.md`
4. Say which result keeps, restricts or discards each claim, grade it S0 to S3, and treat an empty output as a full success.

Born from: crucible. Lens: Shevirah and tikkun. Parents: limit-claim-falsifier, crucible-note-reads-vs-progress.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
