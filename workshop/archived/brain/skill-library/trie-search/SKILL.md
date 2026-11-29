---
name: trie-search
description: Build a prefix trie over many strings for fast autocomplete and prefix lookup - insert with optional weight and payload, exact lookup, top-N completions ranked by weight then alphabetically, delete, count of words under a prefix, and longest common prefix of a set. Use this whenever Max wants autocomplete or type-ahead for ticker symbols, company names, commands or skill names, "find everything starting with X", "how many symbols start with BRK", prefix search over a big list, a ranked suggestion box, or the common prefix of a group of strings. Pairs with edit-distance, bloom-filter, skill-finder.
---

# trie-search

A trie stores strings one character per level, so every string with the same prefix shares a path. Finding all words that start with "AA" is one short walk plus the size of the answer, not a scan of the whole list, and each node's word count answers "how many start with X" instantly. Weights let the best matches (most traded, most used) come first.

## The tool (ships with this skill)

`trie.py` - pure stdlib, selftest 8/8:

```
from trie import Trie, longest_common_prefix
t = Trie(); t.insert("AAPL", weight=9, payload={"name": "Apple"}); t.insert("AAL", weight=3)
t.complete("AA", limit=5)    # -> [("AAPL", 9, {...}), ("AAL", 3, None)]
t.count_prefix("AA"); t.get("AAPL"); t.delete("AAL"); longest_common_prefix(["flow", "flower"])
python trie.py --selftest    # 300 random prefix queries over 825 words match brute-force filter+sort exactly
```

- Ranking: weight descending, then alphabetical; `limit=None` returns all. Re-inserting a word updates its weight/payload without double counting.
- `delete` prunes dead branches; `count_prefix` is O(len(prefix)); non-str keys, NaN weights and negative limits are rejected.

## Uses and limits

Use it for symbol/name type-ahead, grouping tickers by prefix (share classes like BRK.A/BRK.B), or command lookup. Caveat: it is exact-prefix only - a typo in the first characters finds nothing, and memory is one dict per character, so millions of long strings get heavy. For "did you mean" on misspellings use edit-distance; for a cheap "have I seen this exact string" membership test use bloom-filter.
