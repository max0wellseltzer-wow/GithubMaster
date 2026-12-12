---
name: masterfile-absent-decision-fraction
description: Use this whenever MASTERFILE.md is trusted as the full decision record; it finds which D92-D152 numbers it never mentions and splits that remainder by halves.
---

# masterfile-absent-decision-fraction

1. Run `grep -oE 'D[0-9]+' MASTERFILE.md | cut -c2- | sort -un | awk '$1>=92&&$1<=152{s[$1]=1} END{for(i=92;i<=152;i++) if(!s[i]) n++; print n+0, "of 61 absent"}'` to count absent numbers.
2. Rerun printing the missing numbers, then split them into lower and upper halves.
3. For each half, check whether the file explains the gap through its old plus 23 note. What stays unexplained is the residual.

Born from: free-play. Lens: Curie's residual. Parents: decision-ids-that-never-reached-the-plan, capillary.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
