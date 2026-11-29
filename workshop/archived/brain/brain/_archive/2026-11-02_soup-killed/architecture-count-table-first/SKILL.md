---
name: architecture-count-table-first
description: Runs the crucible protocol on the project count claimed in ARCHITECTURE.md, reading the whole name table before counting. Use this whenever a doc states how many projects exist and nobody has tallied them.
---

# architecture-count-table-first

1. Quote ARCHITECTURE.md line 1 as the claim: eleven submodule projects plus four plain folders. Quote the last line of brain/library/fascinations.md beside it.
2. Run `grep -o "tv-[a-z]*" ARCHITECTURE.md | sort | uniq -c | sort -rn` and read the whole table first, noting any name you did not ask about.
3. Keep the claim if 15 distinct tv names appear, restrict it to tv-named projects if fewer, discard it if more. Grade S0 to S3. A null result is a full success.

Born from: crucible. Lens: Tukey. Parents: empty-hub-claim-crucible, doc-truth.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
