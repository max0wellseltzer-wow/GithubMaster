---
name: savings-number-recompute
description: Recompute every figure in brain/savings/2026-10-31_cost-truth.md from its stated source. Use this whenever Max quotes a savings number.
---

# savings-number-recompute

1. Extract numbers with units: `grep -noE '\$?[0-9][0-9,.]*(%| tokens| bytes| ms| MB| KB| lines| files)?' brain/savings/2026-10-31_cost-truth.md`.
2. Find the sentences naming a source: `grep -nE 'git |wc |grep |\.json|\.tsv|\.md' brain/savings/2026-10-31_cost-truth.md`. Rerun each named command and print the new value beside the old.
3. Print MATCH, DIFFERS or NO-SOURCE per number, and the residual (new minus old) for those that differ.

Parents: numbers-pass (every number appears in its source) x receipt-vault (inputs sealed) x S1 numerically certified with a second route

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
