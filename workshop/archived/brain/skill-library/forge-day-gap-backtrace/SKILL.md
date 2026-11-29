---
name: forge-day-gap-backtrace
description: Use this whenever tv-forge history is needed for a given day; starting from the final entry it lists dates with no entry and counts recorded check results.
---

# forge-day-gap-backtrace

1. Start from the last entry of tv-forge/progress.txt, dated 2026-10-15, and walk back to Session 0 on 2026-10-09.
2. Run `grep -o '^20[0-9-]*' tv-forge/progress.txt | sort | uniq -c; grep -ci 'passed' tv-forge/progress.txt`.
3. Dates from 10-09 to 10-15 missing in the output are unrecorded days. Report them with the passed count.
4. Put findings in a note for Max, never in the file.

Born from: negative-space. Lens: Shannon's inversion. Parents: forgery-plan, alert-forge.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
