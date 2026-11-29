---
name: drill-limits-crosscheck
description: Finds a silent assumption in fire drill 1 about bounds and checks it against the signed limits. Use this whenever a drill answer touches loss, size or stop conditions.
---

# drill-limits-crosscheck

1. Run `grep -n -i -E "limit|loss|stop|cap" brain/_drills/2026-10-27_fire-drill-1.md tv-exec/limits.toml` to see where both files speak of bounds.
2. Write one assumption the drill makes without saying so.
3. Quote the limits.toml line that confirms or refutes it.
4. Give a prior for the assumption and how many times likelier that line is if it holds than if it does not.

Born from: counterweight. Lens: Bayes. Parents: limit-headroom, controlled-fire.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
