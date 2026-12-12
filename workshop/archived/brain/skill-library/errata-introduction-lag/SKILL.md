---
name: errata-introduction-lag
description: Use this whenever you need to see what tv-core/errata.md omits, namely how long each fault lived before it was found, and which rows name no check that would have caught it.
---

# errata-introduction-lag

1. Run `awk 'NF && !/^#/{n++; if (tolower($0) ~ /test|check|plant/) c++} END{print n+0" rows, "c+0" name a check"}' tv-core/errata.md` to count rows that name a catching check.
2. Treat each row without one as a given result. Walk back from the fix to the commit that introduced the fault, using git log -S on the fixed text.
3. Report a table of row, introduced, found and lag in days, since the file records none of these.
4. Print the table only and leave the errata file untouched.

Born from: negative-space. Lens: Shannon's inversion. Parents: writer-pen, errata-class-quota-ranking.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.
