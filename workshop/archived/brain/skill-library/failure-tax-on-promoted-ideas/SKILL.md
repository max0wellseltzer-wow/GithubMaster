---
name: failure-tax-on-promoted-ideas
description: Use this whenever a decisions table promotes ideas that rely on stock data. It groups FAILURES.txt by cause and checks whether any non-dropped idea names that cost or the link it assumes.
---

# failure-tax-on-promoted-ideas

1. Group causes with `cut -f3 data/stocks/FAILURES.txt | sort | uniq -c | sort -rn | head`.
2. List promoted rows by running `grep '^| ' brain/ideas/2026-11-02_idea-decisions.md | grep -v DROP | head -20`.
3. For each promoted idea, search its text for data, bars or yahoo. The hidden link is that the ideas use symbols that downloaded.
4. Report symbols unpaid for and any idea with no evidence of that flow. Edit nothing.

Born from: promotion-tax. Lens: Mycorrhizal networks (contested). Parents: promoted-phrase-tax-trace, promoted-fate-vs-limits-tax.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
