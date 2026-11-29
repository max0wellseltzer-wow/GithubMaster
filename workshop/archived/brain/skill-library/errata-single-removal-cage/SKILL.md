---
name: errata-single-removal-cage
description: Use this whenever tv-lens/errata.md and data/bus/score_report_latest.json invite more guards; the cage allows exactly one named removal and no additions.
---

# errata-single-removal-cage

1. Obvious skill, banned: tally errata classes and propose a new guard for each.
2. Cage: the output holds exactly one removal and zero additions.
3. Run `grep -o "\[[A-Z]*\]" tv-lens/errata.md | sort | uniq -c | sort -rn | head -5`, then read E24, where the guard _shared_chains_untouched counted another process's append.
4. List keys with `grep -o '"[a-z_]*":' data/bus/score_report_latest.json | sort -u`. Name the one key or guard whose removal would have prevented the most entries.

Born from: cagewright. Lens: Taleb's via negativa. Parents: score-report-blind-read, additions-only-splice.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): the one removal is the hand-declared feature window (E1-E3); became GT537 (HARVEST_2026-11-05.md).
