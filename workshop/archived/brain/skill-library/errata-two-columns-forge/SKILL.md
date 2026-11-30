---
name: errata-two-columns-forge
description: Use this whenever a tv-forge mistake needs review, to set each sampled entry's recorded cause and recorded fix side by side without merging them, printing the table with no edits.
---

# errata-two-columns-forge

1. Run `grep -c '\[[A-Z_]*\]' tv-forge/errata.md` to count classed entries in the errata file.
2. Run `grep -o '\[[A-Z_]*\]' tv-forge/errata.md | sort | uniq -c | sort -rn | head -15` to list the most common classes.
3. For the top three classes, read one entry each, starting at its first occurrence, and copy its recorded cause and recorded fix separately.
4. Write what the cause sees that the fix leaves out, and what the fix does that the cause does not say, without combining them into one verdict.
5. Print the table. tv-forge/errata.md stays unchanged.

Born from: free-play. Lens: Two-Eyed Seeing (Mi'kmaw). Parents: forgery-plan, errata-class-census-cage.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
