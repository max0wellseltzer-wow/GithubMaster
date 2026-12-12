---
name: shared-cause-kill-errata
description: Use this whenever a shared cause is proposed for several tv-lens mistakes, to list which errata entries would refute it, and report them without editing the errata file.
---

# shared-cause-kill-errata

1. Read tv-lens/errata.md and group the entries by their [CLASS] label, since each entry carries one.
2. Run `grep -o '\[[A-Z_]*\]' tv-lens/errata.md | sort | uniq -c | sort -rn` to count entries per class.
3. Write the proposed shared cause in one sentence, then check each entry in the largest class against it.
4. Record every entry whose cause or fix the sentence does not fit, with its E number and date, at once and in full.
5. Print the contradicting entries and the class counts. tv-lens/errata.md stays unchanged.

Born from: register. Lens: Darwin's golden rule. Parents: errata-class-quota-ranking, shared-ground-errata-census.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
