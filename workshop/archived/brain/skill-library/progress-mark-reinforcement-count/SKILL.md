---
name: progress-mark-reinforcement-count
description: Use this whenever you ask if tv-forge/progress.txt is still current, by counting which decision marks later lines reinforce.
---

# progress-mark-reinforcement-count

1. Count marks with `grep -o 'D[0-9][0-9]*' tv-forge/progress.txt | sort | uniq -c | sort -n | head -10`. The lowest counts are least reinforced.
2. Replace "is it stale" with a test. A mark is live if a later dated line cites it.
3. Show each count-1 mark in context, for example with `grep -n 'D165' tv-forge/progress.txt | cut -c1-100`.
4. Report only. Never prune.

Born from: register. Lens: Turing's replacement. Parents: forge-provocation-gaps, forge-days-in-conversation-index.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
