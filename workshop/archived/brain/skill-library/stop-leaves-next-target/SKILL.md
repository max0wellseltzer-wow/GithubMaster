---
name: stop-leaves-next-target
description: Use this whenever a tv-forge session ends, to count how many progress entries name a next target and mention errata, the things every stop should leave behind.
---

# stop-leaves-next-target

1. Run `grep -E "^(Session [0-9]+|2026-)" tv-forge/progress.txt | awk '{n++} /NEXT/{x++} /[Ee]rrata/{e++} END{print n+0" entries, "x+0" name NEXT, "e+0" mention errata"}'`.
2. For entries missing NEXT, read the last sentence of tv-forge/progress.txt and say what the next target would be.
3. Report the gaps to Max. Do not append anything.

Born from: borrowed. Lens: . Parents: forgetting-mentions-floor-count, forgery-plan.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
