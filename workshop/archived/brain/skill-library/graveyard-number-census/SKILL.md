---
name: graveyard-number-census
description: Counts which GRAVEYARD.md lines carry numbers and which only assert a cause. Use this whenever a new idea needs a base rate from the ideas already killed, or a source tag on a past death.
---

# graveyard-number-census

1. Run `awk 'NR>2 && NF {if ($0 ~ /[0-9]/) n++; else w++} END {print n+0, "with numbers", w+0, "without"}' GRAVEYARD.md`.
2. Tag each line with no digit as inferred, told-by-user or copied; digit lines count as observed. Say plainly if no line fits a non-observed tag, because then the tagging is only an analogy.
3. Group the cause words and report how often each repeats, as the base rate for a new idea.
4. Report only, never edit GRAVEYARD.md.

Born from: mechanism. Lens: Superforecasters' outside view. Parents: supernova-seed-priors, graveyard-death-fit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
