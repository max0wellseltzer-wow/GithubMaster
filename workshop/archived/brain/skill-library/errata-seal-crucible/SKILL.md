---
name: errata-seal-crucible
description: Use this whenever a tv-ledger errata claim needs a falsifiable check against the LP-001 seal, graded S0 to S3, where a null result counts as a full success.
---

# errata-seal-crucible

1. Quote the last line of tv-ledger/errata.md and line 2 of living_prompts/LP-001/seal_2026-10-09.json as the two claims, using `tail -n 1 tv-ledger/errata.md && sed -n '2p' living_prompts/LP-001/seal_2026-10-09.json | cut -c1-160`.
2. Build the check with `grep -c 'killed' tv-ledger/errata.md`, then compare that count with any kill count the seal records.
3. Keep, restrict or discard the claim by whether the counts agree, and note which expectation of credit the outcome overturns.
4. Grade the result S0 to S3, and count a null result, where nothing disagrees, as a full success. Change no file.

Born from: crucible. Lens: Vineyard workers (Matthew 20). Parents: limit-claim-falsifier, errata-class-falsifier.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
