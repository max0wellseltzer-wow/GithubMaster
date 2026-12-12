---
name: goal-versus-method-count
description: Counts errata lines about the screener goal against lines about method, then compares with the sleep manifest tiers. Use this whenever the work feels busy and it is unclear whether the stated goal moved.
---

# goal-versus-method-count

1. Run `awk '{l=tolower($0)} l~/plant|skill|harness|protocol/{m++} l~/volume|kraken|screen|signal/{g++} END{print "method",m+0,"goal",g+0}' tv-screener/errata.md`.
2. Run `awk -F'\t' '!/^#/{t[$2]++} END{for(k in t)print k,t[k]}' brain/_sleep/manifest.tsv` to see how many notes sit in each tier.
3. State which result would overturn the belief that method work earned its place, and which would support it.
4. Report both counts beside each other, as harnesses/stay-on-goal/goal-drift-detector.md expects.

Born from: goal-drift. Lens: Vineyard workers (Matthew 20). Parents: screens-versus-errata-ratio, manifest-unlisted-files.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
