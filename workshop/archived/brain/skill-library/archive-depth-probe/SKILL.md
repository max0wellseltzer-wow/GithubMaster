---
name: archive-depth-probe
description: Counts skills-archive files at each folder depth to test whether a count-based threshold only reflects a shallow look. Use this whenever skills-archive is judged by its top-level listing.
---

# archive-depth-probe

1. Run `find skills-archive -type f | awk -F/ '{c[NF-1]++} END{for(d in c) print "depth",d,c[d]}' | sort`.
2. Compare depth 1 with deeper levels. If the picture changes, the 53-entry view was a shallow probe.
3. List entries holding only README.md. These are what remains if the rest were lost.
4. Say which entries could be rebuilt from the rest. Report only.

Born from: operation. Lens: Premeditatio malorum. Parents: threshold-probe-depth-check, skill-foundry.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
