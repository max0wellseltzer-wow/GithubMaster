---
name: errata-date-strip
description: Draws a text strip of errata entries per date so bursts and gaps show before any theory. Use this whenever the ledger errata is about to be summarised.
---

# errata-date-strip

1. Run `grep -o -E '20[0-9]{2}-[0-9]{2}-[0-9]{2}' tv-ledger/errata.md | sort | uniq -c | awk '{s=""; for(i=0;i<$1;i++) s=s"*"; print $2, s}'`.
2. Read the strip first and write down what you notice that nobody asked about, such as a burst day or a gap.
3. Only then open the entries on those dates with grep -n and check the noticing against them.

Born from: free-play. Lens: Tukey. Parents: errata-introduced-date-gap, date-duration-claims.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
