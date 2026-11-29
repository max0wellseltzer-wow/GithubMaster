---
name: failures-population-count
description: Treats FAILURES.txt rows as a population and counts causes of death and renamed rows, then sets the idea reproduction note beside it. Use this whenever judging what survives intake.
---

# failures-population-count

1. Run `cut -f3 data/stocks/FAILURES.txt | sort | uniq -c | sort -rn | head` to count causes of death.
2. Run `awk -F'\t' '$1!=$2' data/stocks/FAILURES.txt | wc -l` to count rows whose symbol was rewritten, the recombined ones.
3. Read brain/ideas/2026-10-27_how-ideas-reproduce.md and note which stages it names that have a recorded survivor.
4. Report totals out of 171 rows.

Born from: evo. Lens: Christ's parable form. Parents: reproduce-before-rejudge, refusal-rows-survival.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
