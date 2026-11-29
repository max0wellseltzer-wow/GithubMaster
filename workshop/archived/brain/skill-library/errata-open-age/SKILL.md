---
name: errata-open-age
description: Use this whenever tv-forward/errata.md is read, to rank entries by age and list what it never records, such as a close date.
---

# errata-open-age

1. `grep -o '^- E[0-9]* \[[A-Z-]*\] ([0-9-]*' tv-forward/errata.md` prints id, class and date of each entry.
2. Subtract each date from today and rank by age. Ask of the oldest why it was not replaced.
3. List which of closed date, fixing commit and owner each entry lacks.
4. Report only; never edit the file.

Born from: negative-space. Lens: Lindy. Parents: errata-introduced-date-gap, screens-versus-errata-ratio.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
