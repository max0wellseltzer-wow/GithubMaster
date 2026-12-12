---
name: desk-passcount-staleness
description: Use this whenever a recorded pass count from tv-desk is quoted; it checks the claim against later seal dates and leaves the open NEXT line unfinished.
---

# desk-passcount-staleness

1. Claim, quoted from tv-desk/progress.txt: "expected CHECK PASSED (tv-desk), 51 passed". Paired line from shared/layout_seals.chain.jsonl: "seal":"seal_2026-10-30.json".
2. Run `grep -o '[0-9]* passed' tv-desk/progress.txt; grep -o 'seal_[0-9-]*' shared/layout_seals.chain.jsonl | sort | tail -n 1`.
3. A seal date after 2026-10-10 restricts the claim to that day. Keep NEXT as is. Grade S0 to S3; a null result is a success.

Born from: crucible. Lens: Wabi-sabi. Parents: date-duration-claims, two-drill-reference-gate.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
