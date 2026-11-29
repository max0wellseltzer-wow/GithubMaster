---
name: economics-mechanism-check
description: Use this whenever tv-lens/progress.txt needs a check of where cost or price actually changes a choice, and where it is only an analogy. Reports only and changes nothing.
---

# economics-mechanism-check

1. Run `grep -n -i 'cost\|budget\|price\|fee\|token' tv-lens/progress.txt | cut -c1-160` from the repo root to list each line that uses an economic term.
2. For each hit, decide whether the term changes a number, a choice, or a gate in the session it describes, or only sits in prose.
3. Count a hit as a real mechanism only when its entry records a value before and after the change. Call every other hit an analogy.
4. For each mechanism, note whether it leaves neighboring entries stronger or weaker, then print the table in chat.

Born from: fascination. Lens: Alexander's fifteen properties. Parents: progress-date-hole, riffle-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
