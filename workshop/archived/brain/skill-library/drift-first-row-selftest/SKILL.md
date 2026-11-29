---
name: drift-first-row-selftest
description: Appends a planted drift row to a temporary copy of the ledger and checks that the chain verifier accepts it and a tampered copy fails. Use this whenever a new ledger has never held a row.
---

# drift-first-row-selftest

1. Copy shared/drift.chain.jsonl into the scratchpad directory.
2. Append one well-formed row there only, then run the chain verifier from chain-query on the copy.
3. Flip one byte and confirm failure; a verifier that cannot fail proves nothing.
4. Compare sha256sum of the original before and after.

Born from: round-one. Lens: pilot. Parents: plant-ledger, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
