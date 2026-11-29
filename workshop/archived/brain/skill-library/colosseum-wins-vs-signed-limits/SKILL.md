---
name: colosseum-wins-vs-signed-limits
description: Use this whenever a prompt variant is promoted from the Colosseum results, to list the top rows beside the limit keys in tv-exec/limits.toml and leave a trace naming which limit no result touched.
---

# colosseum-wins-vs-signed-limits

1. Run `grep '^| ' brain/ideas/2026-10-31_prompt-colosseum/results.md | sort -t'|' -k3 -nr | head -5; grep -E '^max_' tv-exec/limits.toml | cut -d'#' -f1` to print the top rows and the max_ limits.
2. Name the promoted row, such as playoff_g2+sharp, from the first block.
3. For each limit key, say whether the results table measured anything about it. Unmeasured keys are the unpaid cost.
4. Write one line a later worker can find, giving the row, the key and the count of unmeasured keys. Report only.

Born from: promotion-tax. Lens: Stigmergy. Parents: limit-headroom, limits-vs-oldest-step.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
