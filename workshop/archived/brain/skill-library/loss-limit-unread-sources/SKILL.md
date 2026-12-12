---
name: loss-limit-unread-sources
description: Follows one pull between brain/library/lean-study/GUIDE.md and tv-exec/limits.toml to a single count. Use this whenever the study guide is cited as backing for a signed loss limit.
---

# loss-limit-unread-sources

1. The pull: limits.toml sets max_total_loss at 15000, described as 15% since the start, while GUIDE.md lists sources whose fetch failed.
2. Run `grep -i 'loss' brain/library/lean-study/GUIDE.md | grep -c 'HTTPError'` to count loss lines pointing at unread sources.
3. Stop there. Do not open the rest of the 495 lines.
4. Simplest version with the difficulty: 15000 at 15% implies a 100000 base. Report the count and that figure for Max to confirm.

Born from: bounded-fascination. Lens: Shannon's simplification. Parents: lean-guide-read-vs-failed-tax, lean-guide-cold-return-price.

Status: Method judged by two blind Sonnet judges (useful 3, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): 0 loss lines cite an HTTPError; its 15000 premise is stale, limits.toml now says 1200 (HARVEST_2026-11-05.md).
