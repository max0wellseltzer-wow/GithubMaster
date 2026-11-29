---
name: simhash
description: 64-bit SimHash fingerprints of text (word shingles hashed with hashlib, stable across runs and machines), Hamming distance between fingerprints, and a pigeonhole block index that finds every stored fingerprint within k bits of a query without scanning them all. Use this whenever Max wants to detect near-duplicate articles, headlines, filings, prompts, logs or scraped pages, dedupe a news feed as items stream in, store one compact 8-byte fingerprint per document, check "have we already seen something almost identical?", or cluster lightly edited copies of the same text. Pairs with minhash, edit-distance, bloom-filter, and candidate-then-gate.
---

# simhash

SimHash squeezes a whole document into one 64-bit number so that similar documents get numbers that differ in only a few bits, while unrelated documents differ in about half (~32). Comparing two documents is then a single XOR and bit count. The index splits the 64 bits into blocks so a lookup only checks the few stored fingerprints that share a block with the query.

## The tool (ships with this skill)

`simhash.py` - pure stdlib, selftest 8/8:

```
from simhash import simhash, hamming, SimHashIndex, simhash_features
fa = simhash(text_a, k=3); fb = simhash(text_b)   # int in [0, 2^64)
hamming(fa, fb)                                   # 0..64
idx = SimHashIndex(max_distance=6)                # 7 blocks -> exact recall up to 6 bits
idx.add("doc1", fa); idx.query(fb)                # [(distance, key)], all verified <= 6
simhash_features({"feature": weight, ...})        # bring your own features/weights
python simhash.py --selftest   # 1-word edit on 400 words: mean ~3 bits; unrelated: mean ~32
```

- `k` = words per shingle (default 3). Text is lowercased and split on `\w+`, so case and punctuation don't matter. Empty, whitespace-only and punctuation-only text raise ValueError; non-strings raise TypeError.
- `max_distance` sets the block count (k+1). Larger values mean more candidates per query; around 3-6 bits is the useful near-duplicate range for texts of a few hundred words. Short texts move more bits per edit, so use a looser threshold or minhash for them.

## Uses and limits

Use it to drop reworded copies of the same news item before scoring, notice that a scraped page hasn't really changed, or keep a running "seen before" index of 8-byte fingerprints over a large feed. **SimHash vs minhash:** SimHash approximates cosine similarity of weighted feature vectors and stores one compact 64-bit fingerprint per document, compared by Hamming distance. MinHash estimates Jaccard set overlap from a signature of many hashes (e.g. 128), and its banding gives a tunable similarity threshold. Pick SimHash for storage-light dedupe of long, nearly identical texts. Pick minhash when you need an actual similarity estimate or care about moderate overlap (J ~ 0.3-0.8), where SimHash distances get noisy. Neither one understands meaning, and both are approximate, so confirm borderline pairs with edit-distance (candidate-then-gate).
