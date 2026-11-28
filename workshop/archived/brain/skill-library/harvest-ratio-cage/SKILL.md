---
name: harvest-ratio-cage
description: Reports how many bytes each sleep root took per item, with tests.json held out of reach as size-only. Use this whenever a sleep review wants to pull more of the test file than it can account for.
---

# harvest-ratio-cage

1. Banned skill: summarizing tv-tests/tests.json into the review. The cage is that this skill may only run `wc -c tv-tests/tests.json` and `wc -l tv-tests/tests.json`, and never print its body.
2. Run `awk -F'\t' 'NR>1{printf "%s took %d bytes per item\n",$1,$4/$5}' brain/_sleep/roots.tsv` to see what each root took.
3. Compare the five rows. A root that took more per item than the one before needs a stated need.
4. Report what was given back, meaning which REVIEW file each row names. Change nothing.

Born from: cagewright. Lens: Honorable Harvest (Kimmerer). Parents: harvest-source-add, handicap-test.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
