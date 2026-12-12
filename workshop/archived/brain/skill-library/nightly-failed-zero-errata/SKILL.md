---
name: nightly-failed-zero-errata
description: Use this whenever a FAILED count of zero in nightly_console.log is trusted, to test it against the error classes recorded in tv-forge/errata.md.
---

# nightly-failed-zero-errata

1. Run `grep -c "'FAILED': 0" data/nightly/nightly_console.log; grep -o '\[[A-Z_-]*\]' tv-forge/errata.md | sort | uniq -c | sort -rn | head`.
2. For each errata class, ask if a counter of REWRITTEN, CURRENT, APPENDED and FAILED could show it.
3. Name the class that would pass as zero failures and print its errata line.
4. State which earned trust the zero does not deserve.

Born from: counterweight. Lens: Vineyard workers (Matthew 20). Parents: nightly-log-quote-ledger, errata-class-falsifier.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.
