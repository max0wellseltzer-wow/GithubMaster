---
name: errata-missing-detector
description: Use this whenever you ask what tv-lens/errata.md never records, namely how each mistake was found and what now guards against it.
---

# errata-missing-detector

1. Run `grep -o '\[[A-Z]*\]' tv-lens/errata.md | sort | uniq -c | sort -rn` to count entries per CLASS.
2. Run `grep -c -i 'test' tv-lens/errata.md` and compare it with the entry count, since each entry holds one date and no detector.
3. Strip names and files from three entries and keep the cause, fix, guard relation. List classes where the guard is absent. Report only.

Born from: negative-space. Lens: Gentner structure mapping. Parents: bid-ask-trade, crispr-errata-immunity.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
