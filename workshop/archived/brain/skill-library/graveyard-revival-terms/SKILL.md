---
name: graveyard-revival-terms
description: Reports which GRAVEYARD.md entries lack a date of death and a revival condition, and drafts the missing line for each in the reply. Use this whenever a killed idea is proposed again or a new "no" is about to be filed.
---

# graveyard-revival-terms

1. Run `awk '/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]/{d++} END{print d+0" dated lines of "NR}' GRAVEYARD.md` to count dated lines against all 40.
2. Run `grep -c -i -E 'revive|reopen|unless|would change' GRAVEYARD.md` to count stated revival conditions.
3. For each entry, draft in the reply the date, the cost spent, and the result that would reopen it. Never edit GRAVEYARD.md.

Born from: negative-space. Lens: PaRDeS. Parents: graveyard-number-census, graveyard-death-fit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
