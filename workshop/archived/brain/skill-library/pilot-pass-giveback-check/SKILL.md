---
name: pilot-pass-giveback-check
description: Reads the pilot RESULT pass lists and asks what each passing skill took and what it gave back. Use this whenever a sample pass list is quoted.
---

# pilot-pass-giveback-check

1. Run `awk -F, '/sample [AB] passes/{print substr($0,1,40), NF}' brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md` to count names per sample.
2. Surprise to test: the lists are bare names, so check each for a stated need or return.
3. Report names with no stated need or return as a count, and propose one line each. Change nothing.

Born from: birth-by-use. Lens: Honorable Harvest (Kimmerer). Parents: skill-maestro, harvest-take-giveback-count.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
