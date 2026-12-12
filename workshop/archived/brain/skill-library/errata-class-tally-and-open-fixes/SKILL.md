---
name: errata-class-tally-and-open-fixes
description: Use this whenever the tv-blend errata need a quick reading of which failure classes dominate and which entries name no fix, so the visible tally and the unstated fixes are both reported.
---

# errata-class-tally-and-open-fixes

1. Run `grep -o '\[[A-Z_]*\]' tv-blend/errata.md | sort | uniq -c` to tally each class in brackets. This is the visible picture.
2. Run `grep -c '^- E' tv-blend/errata.md` and `grep -c 'Fix' tv-blend/errata.md` to compare entries against lines that state a fix.
3. Run `grep -n '^- E' tv-blend/errata.md` and report the IDs whose text carries no fix, since the tally hides them.
4. Report both views in one note without ranking any class as more serious.

Born from: register. Lens: Zahir and batin. Parents: errata-promotion-scamper, errata-path-attention-tally.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
