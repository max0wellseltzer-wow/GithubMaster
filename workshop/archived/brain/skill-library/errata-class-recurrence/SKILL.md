---
name: errata-class-recurrence
description: Counts bracketed classes in the lens errata and finds the oldest class that keeps recurring, then proposes use-based feedback for rule misfires. Use this whenever a new rule is about to be added after a when-to-use failure.
---

# errata-class-recurrence

1. Run `grep -o -E "\[[A-Z_-]+\]" tv-lens/errata.md | sort | uniq -c | sort -rn` to count entries per class.
2. For the class with the earliest date that still recurs, read its entries and mark each where a rule was applied in the wrong situation.
3. For each marked entry, do not draft another rule. Propose a use-based signal, such as how often the check fired and was overridden.
4. Report class, entry ids, first and last dates and the signal. Edit nothing.

Born from: outside. Lens: Lindy. Parents: crispr-errata-immunity, errata-class-prediction-lock.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
