---
name: fetched-host-cage
description: Bans the obvious relevance summary of the fetched corpus against forward progress and allows only a count per host. Use this whenever the library looks large and its use unclear.
---

# fetched-host-cage

1. Ban any skill that judges fetched texts against tv-forward/progress.txt.
2. Run `cut -f4 brain/library/fetched.tsv | cut -d/ -f3 | sort | uniq -c | sort -rn | head -5`.
3. Output the five counts with no commentary.
4. Never write to either file.

Born from: cagewright. Lens: Six Hats. Parents: code-cage, fetch-cap-promotion-cost.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
