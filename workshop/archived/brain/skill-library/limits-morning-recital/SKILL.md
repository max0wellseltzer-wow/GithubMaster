---
name: limits-morning-recital
description: Use this whenever you want a daily practice that turns the signed limits in tv-exec/limits.toml into recall, by reciting them first and then diffing the recital against the file.
---

# limits-morning-recital

1. Write each limit name and value from memory before opening anything.
2. Run `awk -F'=' '/^max_/{gsub(/[ "]/,"",$2); sub(/#.*/,"",$2); print $1, $2}' tv-exec/limits.toml` to print the actual values.
3. Count mismatches between recital and file, and note which limit was missed most often over days.
4. For a given loss figure, state what share of max_total_loss it uses. Report only and never edit the file.

Born from: free-play. Lens: Yoga darshana. Parents: colosseum-wins-vs-signed-limits, sleep-reads-signed-limits-count.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
