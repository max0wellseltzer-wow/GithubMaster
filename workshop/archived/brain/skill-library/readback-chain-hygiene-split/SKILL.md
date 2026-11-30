---
name: readback-chain-hygiene-split
description: Use this whenever shared/readbacks.chain.jsonl is audited for memory hygiene, to separate checks within our control from content we cannot change.
---

# readback-chain-hygiene-split

1. Parse each of the 16 lines with ConvertFrom-Json and confirm seq is contiguous and each prev equals the prior hash.
2. Note the 10076 byte size against any cap Max has set.
3. Scan body.instruction text with Select-String for tokens, keys, or absolute user paths.
4. Report findings in two lists, ours to fix and not ours. Never rewrite the chain.

Born from: mechanism. Lens: Stoic dichotomy of control. Parents: already-answered-in-readbacks, parallel-copy-token-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
