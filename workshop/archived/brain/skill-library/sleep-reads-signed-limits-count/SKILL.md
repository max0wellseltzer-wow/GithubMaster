---
name: sleep-reads-signed-limits-count
description: Use this whenever you wonder if the sleep pass reads anything touching Max's signed limits, answered as one count with a stated stop.
---

# sleep-reads-signed-limits-count

1. Run `grep -c -i 'tv-exec\|limits' brain/_sleep/sources.txt` to count source lines touching the limits.
2. List the limit keys with `grep -o '^max_[a-z_]*' tv-exec/limits.toml`.
3. Stop after those two outputs. If the count is 0, report that sleep does not read the limits and add no source.

Born from: bounded-fascination. Lens: Wu wei. Parents: colosseum-wins-vs-signed-limits, limit-headroom.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
