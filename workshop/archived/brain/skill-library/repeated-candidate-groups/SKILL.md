---
name: repeated-candidate-groups
description: Groups the 80 CANDIDATE rows of shared/fascination.chain.jsonl by identical text and shows which copy was graded. Use this whenever you count ideas in the fascination chain.
---

# repeated-candidate-groups

1. With python -I read shared/fascination.chain.jsonl and group rows by body.text. 24 text values repeat, one up to 3 times.
2. For each group print seqs, times and source.
3. Mark which seq a GRADE targets, if any.
4. Print the count of distinct candidates after folding. The chain is append-only, so output is a derived list, never an edit.

Born from: birth-by-use. Lens: pilot. Parents: fascination-graveyard, readbacks-silent-since.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 1). Not yet run on real work.
