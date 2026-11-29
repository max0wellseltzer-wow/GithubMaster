---
name: move-log-uncapped-moves
description: Counts logged moves that have no archived copy, since a loss there cannot be undone. Use this whenever the move log or tv-guard errata is reviewed for downside.
---

# move-log-uncapped-moves

1. Run `grep '^- 20' brain/_the-move/move-log.md | grep -vc '_archive'` to count dated moves with no archive mention.
2. Run `grep -c '^- 20' brain/_the-move/move-log.md` for the total, so the first count has a denominator.
3. Match each uncapped move against tv-guard/errata.md entries and note which an erratum already covers. Change nothing.

Born from: evo. Lens: Convexity. Parents: gray-goo-guard, shared-ground-errata-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
