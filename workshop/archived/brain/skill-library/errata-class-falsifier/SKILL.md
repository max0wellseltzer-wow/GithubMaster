---
name: errata-class-falsifier
description: Tries to break the errata header claim that every mistake carries a CLASS. Use this whenever an append-only log is trusted for its tags, and treat a null result as full success.
---

# errata-class-falsifier

1. Claim: "# errata (append-only: every mistake found in tv-forge, its cause and its fix; each carries a [CLASS])". Run `grep -v '^#' tv-forge/errata.md | grep -v '^$' | grep -vc '\[[A-Za-z_-]*\]'`.
2. Run `wc -c brain/atlas/notes.jsonl`. Zero bytes means no atlas claim exists to test.
3. Count 0 keeps it, a few restricts it to entry lines, many discards it. Grade S0 to S3.

Born from: crucible. Lens: De Bono provocation. Parents: errata-class-counterparty, finder-tries-counter.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
