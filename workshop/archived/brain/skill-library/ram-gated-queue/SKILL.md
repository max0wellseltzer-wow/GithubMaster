---
name: ram-gated-queue
description: Run many small model calls only while free RAM stays above a limit, resuming after any stop. Use for batches on this 3.9 GB PC when another job holds the heavy slot.
---

# ram-gated-queue

1. Set `EXAM_MIN_FREE_MB=700` and `EXAM_DEADLINE`.
2. Run one call at a time in the background.
3. Expect waits. Report what didn't finish rather than raising the limit on your own.

Parents: Token board's 700 MB limit x Colosseum's 30-70 s calls

Status: Method only: not yet tested on this project.
