---
name: long-held-pens
description: Ranks matched claim and release pairs in shared/writer.chain.jsonl by how long the pen was held and flags those ended by an OVERRIDE. Use this whenever a pen looks stuck.
---

# long-held-pens

1. With python -I pair each RELEASE's body.released_seq to its CLAIM in shared/writer.chain.jsonl (346 pairs). Compute hours held from time_utc.
2. Print the median (about 30 seconds) and the ten longest, with label and seq. The longest is about 37 hours.
3. For the 3 OVERRIDE rows print body.overrides_seq, body.by and whether the held claim was theirs.
4. Mark pairs over one hour whose release came from a different label than the claim.

Born from: birth-by-use. Lens: pilot. Parents: writer-pen, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
