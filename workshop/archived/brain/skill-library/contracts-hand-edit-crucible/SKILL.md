---
name: contracts-hand-edit-crucible
description: Use this whenever CONTRACTS.md is trusted as generated; it tests the never-edit-by-hand claim against tv-ledger/progress.txt for repair or hand edit traces and shows any repair as a dated line.
---

# contracts-hand-edit-crucible

1. Quote the claim '# CONTRACTS (generated from tv-core/tv_core/contracts.py; never edit by hand)' and the ledger line naming repair from tv-ledger/progress.txt.
2. Run `grep -n -i "repair\|by hand\|contracts" tv-ledger/progress.txt CONTRACTS.md | cut -c1-120` to see where repairs or hand edits are admitted.
3. Keep if none is admitted, restrict if a repair touched contract fields, discard if a hand edit is logged.
4. Grade S0 to S3. A null result is a full success.

Born from: crucible. Lens: Kintsugi. Parents: old-tier-claim-crucible, crucible-note-reads-vs-progress.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
