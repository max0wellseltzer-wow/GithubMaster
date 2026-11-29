---
name: rarest-errata-class
description: Use this whenever tv-lens errata gain an entry, to find the rarest class and test whether the notes record anyone reading it.
---

# rarest-errata-class

1. Run `grep -o "\[[A-Z]*\]" tv-lens/errata.md | sort | uniq -c | sort -n | head -3` to show the rarest tags.
2. Claim one is E24 [CONCURRENCY]: the guard compared the shared chains' bytes before and after the run. Claim two is the first key line from head -5 brain/note_reads.json.
3. Run `grep -c "errata" brain/note_reads.json`. A 0 means the lone class was never read.
4. Keep, restrict or discard, grade S0 to S3, and treat null as success.

Born from: crucible. Lens: Parable of the lost sheep (Luke 15). Parents: errata-class-recurrence, graveyard-errata-class-crossing.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
