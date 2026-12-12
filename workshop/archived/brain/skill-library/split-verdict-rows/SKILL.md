---
name: split-verdict-rows
description: Reads only the decision rows where the two reviewer verdicts differ and prints each split beside its mark. Use this whenever the idea decisions table is summarized or a later edit repairs a verdict.
---

# split-verdict-rows

1. Banned skill: counting DROP against other verdicts. Read only rows where the two verdicts differ.
2. Run `grep -n -E "\['[A-Z]+', '[A-Z]+'\]" brain/ideas/2026-11-02_idea-decisions.md | grep -v -E "\['([A-Z]+)', '\1'\]" | cut -c1-160 | head -20`.
3. For each split row, print its score and final mark on one line, so the disagreement stays visible.
4. Run `grep -n "errata E" tv-lab/progress.txt` and compare how E6 recorded its repair. Empty output from step 2 is a valid result.

Born from: cagewright. Lens: Kintsugi. Parents: idea-verdict-hole, blockchain-decisions.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
