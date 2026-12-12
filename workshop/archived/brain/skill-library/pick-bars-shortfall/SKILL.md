---
name: pick-bars-shortfall
description: Use this whenever screen picks are cited as vetted, to count promoted rows per screen and test the assumed symbol link into the stock manifest.
---

# pick-bars-shortfall

1. Run `cut -d'"' -f4 data/forward/screen_picks.jsonl | sort | uniq -c` to count promoted rows per screen.
2. Run `grep -o '"bars": [0-9]*' data/stocks/MANIFEST.jsonl | awk '$2<20' | wc -l`, the manifest rows with fewer bars than the 20 a dv20 filter needs.
3. For one picked symbol, run grep on its quoted symbol in the manifest and read its last row for bars and update.
4. Report the link as unproven unless an update row follows the as_of date.

Born from: promotion-tax. Lens: Mycorrhizal networks (contested). Parents: screen-promotion-vs-errata, failure-tax-on-promoted-ideas.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
