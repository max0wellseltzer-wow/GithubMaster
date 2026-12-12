---
name: urn-pool-log
description: Turns the pilot result into an urn log that adds neighbours after a skill's first use. Use this whenever a pilot sample is appended.
---

# urn-pool-log

1. Count skills named per sample with `grep 'passes:' brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md | awk -F: '{n=split($2,a,","); print $1, n}'`.
2. Write the bare impression first, only those counts and names.
3. Mark each name as a first use, then list its neighbours as eligible next.
4. Fit growth only with six or more samples. With fewer, report that a plateau cannot be told from no growth.

Born from: outside. Lens: Stoic assent. Parents: pilot-pass-giveback-check, write-ahead-log.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
