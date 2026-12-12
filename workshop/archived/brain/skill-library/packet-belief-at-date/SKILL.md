---
name: packet-belief-at-date
description: Use this whenever you ask what mindpack/packets/fable-tvscreener-001.md held on a past date, and need to know if event sourcing adds anything.
---

# packet-belief-at-date

1. List dated lines with `grep -n -E '20[0-9]{2}-[0-9]{2}-[0-9]{2}' mindpack/packets/fable-tvscreener-001.md | cut -c1-100`.
2. List revisions with `git log --format='%h %ad %s' --date=short -- mindpack/packets/fable-tvscreener-001.md`.
3. With one revision this is analogy only. With several, view each using git show and note what each version holds open.
4. Write the question the difference raises.

Born from: mechanism. Lens: Leonardo's saper vedere. Parents: packet-domain-fit, packet-sleep-gap.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
