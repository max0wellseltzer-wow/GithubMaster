---
name: minhash
description: Estimate Jaccard similarity between sets with MinHash signatures and find near-duplicate pairs among many items with LSH banding, without comparing every pair. Use this whenever Max wants to dedupe near-identical texts/headlines/news/filings/prompts/skills, find "almost the same" items, cluster similar token sets or symbol lists, measure overlap between baskets or watchlists, detect copy-paste or reworded duplicates, or asks "which of these are basically the same?" over more items than an all-pairs comparison can handle. Pairs with edit-distance, candidate-then-gate, and bloom-filter.
---

# minhash

Jaccard similarity is shared items divided by total distinct items. MinHash squeezes each set into a short signature where the share of matching slots estimates that number, and LSH banding buckets the signatures so only plausibly similar items are ever compared. Near-duplicate search over thousands of items then costs about linear time instead of all pairs.

## The tool (ships with this skill)

`minhash.py` - pure stdlib, selftest 8/8:

```
from minhash import shingles, signature, jaccard_estimate, exact_jaccard, lsh_candidates
sa = signature(shingles(text_a.lower(), 4), num_perm=128, seed=1)
jaccard_estimate(sa, sb); exact_jaccard(set_a, set_b)
lsh_candidates({"id1": sa, "id2": sb, ...}, bands=32, rows=4)   # set of (key, key) pairs
python minhash.py --selftest   # 5 pairs J 0.05..0.82, num_perm=256: max |estimate - exact| 0.050
```

- Estimate std ~ sqrt(J(1-J)/num_perm); all signatures being compared must share num_perm and seed.
- LSH catches pairs above roughly (1/bands)^(1/rows) (32x4 -> about 0.42); more rows = stricter, more bands = more recall. bands*rows must not exceed num_perm.
- shingles(text, k) = character k-grams; pass a token set instead for word-level similarity. Empty sets are rejected.

## Uses and limits

Use it to collapse reworded duplicate headlines before scoring them, find near-copy skills or prompts, group watchlists with heavy overlap, or pre-filter candidate pairs that a slower exact check then confirms (the candidate-then-gate pattern: LSH proposes, exact_jaccard or edit-distance decides). Main caveat: it measures set overlap, not order or meaning, so "rates up, stocks down" and "stocks up, rates down" look similar, and LSH is probabilistic (a pair near the threshold can be missed). Unlike edit-distance, which scores two strings exactly and costs O(len^2) per pair, MinHash is approximate but scales to many items.
