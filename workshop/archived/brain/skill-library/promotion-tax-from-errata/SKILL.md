---
name: promotion-tax-from-errata
description: Use this whenever a colosseum promotion needs its unpaid costs read off the lens errata, including who could have halted it.
---

# promotion-tax-from-errata

1. Read the promoted rows with `tail -8 brain/ideas/2026-10-31_prompt-colosseum/results.md`.
2. Tally errata by class with `grep -o '^- E[0-9]* \[[A-Z-]*\]' tv-lens/errata.md | cut -d' ' -f3 | sort | uniq -c | sort -rn`.
3. Pair each promoted row with a class whose fix it skipped.
4. Name who could halt at the first defect. Report only.

Born from: promotion-tax. Lens: Andon cord. Parents: promoted-phrase-tax-trace, promoted-fate-vs-limits-tax.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
