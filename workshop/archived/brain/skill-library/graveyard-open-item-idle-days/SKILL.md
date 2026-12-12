---
name: graveyard-open-item-idle-days
description: Counts the days since GRAVEYARD.md's two open items last had a commit, to show whether open problems are being worked or left. Use this whenever you pick the next research job.
---

# graveyard-open-item-idle-days

1. Read the "Still open" section of C:/Autotrade/GRAVEYARD.md. It names G2 on BTC and ETH (underpowered) and the unported scanner items.
2. Run `git -C C:/Autotrade log -1 --format=%cs -S"G2" --` and the same for the scanner names purplecloud21 and volumedivergence.
3. Compute days idle against 2026-11-01.
4. Report two open items against six dead ones. Pick the one idle longest as the likely avoided work. Nothing here is tradable.

Born from: birth-by-use. Lens: pilot. Parents: nightly-last-mark-per-step, since-last-sleep-diff.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Not yet run on real work.
