---
name: token-cut-unmeasured-claims
description: Lists percentage claims in the token cuts note that carry no date, so each cut can later be paired with a measured outcome. Use this whenever a token saving is quoted from it.
---

# token-cut-unmeasured-claims

1. Count percent lines with no ISO date using `grep -nE '[0-9]+(-[0-9]+)?%' brain/ideas/2026-10-29_token-cuts.md | grep -vE '20[0-9]{2}-[0-9]{2}-[0-9]{2}' | wc -l`.
2. Rerun it with head -20 in place of wc -l and mark each line as baseline or forecast.
3. For each line, write the pair the note cannot hold alone, the cut and its later measured result.
4. Report the gaps only and leave the note unedited.

Born from: negative-space. Lens: Conceptual blending. Parents: unmeasured-claim-sorter, token-cuts-niche-grid.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
