---
name: decision-id-session-reconcile
description: Reconciles decision ids cited in brain/ideas/2026-10-31_lean-experiments.md against those logged in tv-core/progress.txt, as a short routine to repeat each session. Use this whenever a note cites a D number.
---

# decision-id-session-reconcile

1. Quote "Helper effort medium (D197)" from the lean experiments note and the last line of tv-core/progress.txt, which ends at D191.
2. Run `grep -o "D19[0-9]" tv-core/progress.txt brain/ideas/2026-10-31_lean-experiments.md | sort | uniq -c` and see which file holds D197.
3. If D197 is absent from progress.txt, mark the claim unlogged and restrict it. If present, keep it. If numbers conflict, discard it. Grade S0 to S3. A null result is a full success.
4. At each session start rerun it and report the date and counts.

Born from: crucible. Lens: Yoga darshana. Parents: trial-count-gap, crucible-note-reads-vs-progress.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
