---
name: landed-code-seven-day-list
description: Use this whenever the pilot reports passes at landing but nothing about whether landed code survived seven days.
---

# landed-code-seven-day-list

1. Run `awk '/passes:/{print $2, gsub(/,/,",")+1}' brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md` for names per sample.
2. Note RESULT.md records passing, not survival, which is the larger open problem.
3. From 2026-11-08, run git log with --since and --stat on each landed path and count days survived.
4. Report in days per project. Report only.

Born from: empty-job. Lens: Hamming. Parents: scratch-landing-audit, landing-inbox.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
