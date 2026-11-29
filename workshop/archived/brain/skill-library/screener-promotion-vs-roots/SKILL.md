---
name: screener-promotion-vs-roots
description: Use this whenever a tv-screener/errata.md fix was promoted. It shows what the promotion cost against brain/_sleep/roots.tsv.
---

# screener-promotion-vs-roots

1. Run `grep -c killed tv-screener/errata.md; tail -n 1 brain/_sleep/roots.tsv | cut -f2,4,6` from the repo root. It prints how many errata lines mention killed, then the newest root id, its l1_bytes and its review file.
2. Reduce to one promoted entry with `tail -n 1 tv-screener/errata.md`, which is the newest errata line, and pair it with the last row of roots.tsv.
3. Compare the dates in that pair. The errata fix is dated 2026-10-29, but the newest root, 0db25796b238, dates from 2026-10-27, so the promotion is still unpaid.

Born from: promotion-tax. Lens: Shannon's simplification. Parents: errata-promotion-scamper, zero-or-missing-roots-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
