---
name: fetch-cap-promotion-cost
description: Use this whenever the fetch log's promoted items need their cost shown. It reads brain/library/fetch.log against tv-lab/progress.txt and asks how the size cap and the unfinished work could both be met.
---

# fetch-cap-promotion-cost

1. Run `grep -c -i error brain/library/fetch.log` and `tail -n 2 brain/library/fetch.log` to see failures and the finish line.
2. Run `grep -n -i errata tv-lab/progress.txt | cut -c1-120` to see what the lab later had to correct.
3. Per harnesses/harden/generative-promotion-tax.md, name what was promoted from the 21153 queued items and what stayed unpaid.
4. Name the contradiction, cap against coverage, and one way to satisfy both.

Born from: promotion-tax. Lens: TRIZ. Parents: crucible-note-reads-vs-progress, promoted-phrase-tax-trace.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
