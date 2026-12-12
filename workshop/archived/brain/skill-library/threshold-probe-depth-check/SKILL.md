---
name: threshold-probe-depth-check
description: Finds thresholds in the tv-lens log and checks how deep each was probed, so a cut-off that only held at shallow depth is flagged. Use this whenever a pass or fail line might owe its verdict to a thin probe.
---

# threshold-probe-depth-check

1. Run `grep -n -i -o -E '.{0,40}(threshold|depth|probe).{0,40}' tv-lens/progress.txt | head -n 15` to list threshold lines with context.
2. For each, record the probe depth used and whether a deeper one is logged.
3. Name any item that passed or failed shallow whose verdict a deeper probe could reverse, and say which sense of deserved that would overturn.
4. Report only. Rerun nothing.

Born from: operation. Lens: Vineyard workers (Matthew 20). Parents: log-lens, escape-velocity.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 2, 1). Its commands ran, status EMPTY. Not yet shown to help on a real task.
