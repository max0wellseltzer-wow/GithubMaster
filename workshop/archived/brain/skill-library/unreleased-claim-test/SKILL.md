---
name: unreleased-claim-test
description: Tests the claim that every CLAIM in shared/writer.chain.jsonl is later released, and lists the claims that survive the test. Use this whenever you need to know if a writer pen is still held.
---

# unreleased-claim-test

1. Count the releases that carry released_seq (expected 346) with `grep -c '"released_seq"' shared/writer.chain.jsonl`, then list the CLAIM rows (402), RELEASE rows (400) and OVERRIDE rows (3).
2. Match claims by body.released_seq; for the rest, match by label to the next RELEASE with the same label.
3. The claim is false for any CLAIM left unmatched. Print its seq, time, label and age in hours.
4. Report the newest unmatched claim first.

Born from: lens-verbalized. Lens: pilot. Parents: writer-pen, check-under-concurrent-writers.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
