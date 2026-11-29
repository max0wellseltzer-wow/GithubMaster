---
name: receipts-need-a-ledger
description: Use this whenever a file in receipts is cited as evidence, to check that each receipt stem has more than one artifact, set against the screener cases in tv-screener/tests.json.
---

# receipts-need-a-ledger

1. Quote `head -n 1 receipts/2026-10-12_null_tournament.md` as claim A and `grep -m1 -n null tv-screener/tests.json` as claim B.
2. Run `ls receipts | sed -E 's/\.(ledger\.json|json|md|log)$//' | sort | uniq -c | sort -n | head -5`.
3. A stem with one file falsifies "every receipt has a ledger", so restrict it. All stems with two or more keep it. Discard the claim if most fail.
4. Grade S0 to S3 by failing stems. A clean null is a full success.

Born from: crucible. Lens: . Parents: numbers-pass, card-build-receipt.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
