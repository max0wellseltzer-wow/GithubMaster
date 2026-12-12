---
name: limits-atlas-substitution
description: Use this whenever brain/ideas/2026-10-31_usage-atlas.md states a cost or cap, to test it against Max's signed amounts in tv-exec/limits.toml by substituting each part.
---

# limits-atlas-substitution

1. Run `grep -nEi "limit|usd|cost|loss|budget" brain/ideas/2026-10-31_usage-atlas.md tv-exec/limits.toml`.
2. For each atlas hit, name the silent assumption, such as a currency or a ceiling.
3. Apply substitute, reverse and remove to the matching limits.toml key. Say which atlas claim breaks.
4. Print both quoted lines as evidence. Edit neither file.

Born from: counterweight. Lens: SCAMPER. Parents: colosseum-wins-vs-signed-limits, limit-headroom.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
