---
name: readback-unanswered-instructions
description: Finds instructions in readbacks whose parts never appear in a later ledger line. Use this whenever Max asks whether everything he said was acted on.
---

# readback-unanswered-instructions

1. Split each body.instruction in shared/readbacks.chain.jsonl into its verbs.
2. For each verb phrase grep shared/ and plans/ progress files for a trace.
3. Tag each OBJECT item done, open or META drift.
4. Show the open list only; do not close items on silence.

Born from: round-one. Lens: pilot. Parents: promise-ledger, atavism-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
